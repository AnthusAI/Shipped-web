-- papyrus-procedure-kind: shipped.release.catalog
-- Shipped: catalogue one accepted Reference as a Release.
--
-- The agent shipped-release-catalog (papyrus-site-agents/shipped-release-catalog.yaml) wakes on the Reference change feed's `accepted` change in
-- Shipped's corpus. The identifier agent follows the release-catalog skill (.claude/skills/release-catalog/SKILL.md, the same document Claude Code
-- uses) and only reads: the Reference, the knowledge base's Stories and Concepts for it, and existing Stories. Everything it may answer comes from the
-- site's data in that skill folder (release-catalog.json, scoring.json, projection.json), so this file names no section, verdict, dimension or value.
-- The writes are made here, not by the model: the dedupe is one slug lookup on the release's identity, then either the Reference is added as evidence
-- to the Release it is about, or a Release draft is created with suggested stars. Nothing is published. Run from the repository root so the skill path
-- resolves.

local done = require("tactus.tools.done")
local json = require("tactus.io.json")

local SKILL = ".claude/skills/release-catalog"
local AUTHOR = "Release cataloguer (Tactus)"

Toolset "papyrus" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

-- `Tool.get(name)` finds a toolset by the name it is called with, so each tool this procedure calls itself has a toolset of its own name.
Toolset "papyrus_reference" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_find_story" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_create_story" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_set_story_slug" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_save_story_version" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_link_story_reference" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_link_concepts" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

Toolset "papyrus_suggest_story_rating" {
    type = "plugin",
    modules = {"papyrus_newsroom.tactus_tools"}
}

identifier = Agent {
    provider = "openai",
    model = "gpt-6-luna",
    system_prompt = [[
You are Shipped's release cataloguer. Follow the release-catalog skill step by step. Read the Reference with papyrus_reference, look in the
knowledge base with papyrus_reference_associations and papyrus_search_concepts, and look at a candidate Story with papyrus_find_story. You only read:
you never write anything. Answer only with fields, dimensions and values the site data in the first message names. When you are done, call done.
]],
    skills = {".claude/skills/release-catalog"},
    skills_mode = "full",
    tools = {{name = "papyrus", include = {"papyrus_reference", "papyrus_reference_associations", "papyrus_search_concepts", "papyrus_find_story"}}, done},
    output = {
        is_release = field.boolean{required = true},
        reason = field.string{required = true},
        identity = field.object{required = true},
        section = field.string{required = true},
        verdict = field.string{required = true},
        evidence_kind = field.string{required = true},
        classification = field.object{required = true},
        concepts = field.object{required = true},
        dates = field.object{required = true},
        scores = field.object{required = true},
        score_notes = field.object{required = true},
        entities = field.array{required = true},
        title = field.string{required = true},
        summary = field.string{required = true},
        body = field.string{required = true},
        same_release_story = field.string{required = true}
    }
}

local MAXIMUM_WORK_TURNS = 8
local MAXIMUM_REPORT_ATTEMPTS = 3

local function work_until_done_then_report(agent, first_message)
    done.reset()
    agent{message = first_message}
    local turns = 1
    while not done.called() and turns < MAXIMUM_WORK_TURNS do
        agent{message = "Continue with the next step of the skill. Call done when you have decided."}
        turns = turns + 1
    end
    local report = agent{message = "Report your decision as the structured output.", tools = {}}
    local attempts = 1
    while report.output == nil and attempts < MAXIMUM_REPORT_ATTEMPTS do
        report = agent{message = "Your last reply had no structured output. Reply with every declared output field now.", tools = {}}
        attempts = attempts + 1
    end
    if report.output == nil then
        error("the identifier did not return its structured report after " .. attempts .. " attempts")
    end
    return report.output
end

local function text(value)
    if value == nil then
        return ""
    end
    local trimmed = tostring(value):gsub("^%s+", ""):gsub("%s+$", "")
    return trimmed
end

local function contains(list, wanted)
    for _, value in ipairs(list or {}) do
        if value == wanted then
            return true
        end
    end
    return false
end

local function slug_of(parts)
    local words = string.lower(table.concat(parts, " ")):gsub("[^%w]+", "-"):gsub("^%-+", ""):gsub("%-+$", "")
    return words
end

-- The site's classification, kept to the dimensions and values it names. A dimension may allow several values ("multiple": true).
local function allowed_classification(catalog, answered)
    local kept = {}
    for _, dimension in ipairs((catalog.classification or {}).dimensions or {}) do
        local given = answered[dimension.key]
        if not dimension.concepts and given ~= nil then
            local values = {}
            for _, value in ipairs(dimension.values or {}) do
                values[value.key] = true
            end
            if dimension.multiple and type(given) ~= "string" then
                local chosen = {}
                for _, value in ipairs(json.decode(json.encode(given))) do
                    if values[value] then
                        table.insert(chosen, value)
                    end
                end
                if #chosen > 0 then
                    kept[dimension.key] = chosen
                end
            elseif values[text(given)] then
                kept[dimension.key] = text(given)
            end
        end
    end
    return kept
end

-- The site's dates (release-catalog.json dates), each a YYYY-MM-DD day. A later date is kept only when it is after the first one: the second date
-- (available) is recorded only when it differs from the announcement.
local function allowed_dates(catalog, answered)
    local kept, first = {}, nil
    for position, date_spec in ipairs(catalog.dates or {}) do
        local value = text(answered[date_spec.key])
        if value:match("^%d%d%d%d%-%d%d%-%d%d$") and (position == 1 or (first ~= nil and value > first)) then
            kept[date_spec.key] = value
            if position == 1 then
                first = value
            end
        end
    end
    return kept
end

-- The accepted Concepts the identifier named for each concept dimension (release-catalog.json, "concepts": true), as node keys or names.
local function concept_names(catalog, answered)
    local names = {}
    for _, dimension in ipairs((catalog.classification or {}).dimensions or {}) do
        if dimension.concepts and answered[dimension.key] ~= nil then
            for _, name in ipairs(json.decode(json.encode(answered[dimension.key]))) do
                if text(name) ~= "" then
                    table.insert(names, text(name))
                end
            end
        end
    end
    return names
end

-- Scores on the site's rating dimensions, 1 to 5 in halves; anything else is left out.
local function allowed_scores(scoring, answered, notes)
    local scores, kept_notes = {}, {}
    for _, dimension in ipairs(scoring.dimensions or {}) do
        local value = tonumber(answered[dimension.key])
        if value ~= nil and value >= 1 and value <= 5 and value * 2 == math.floor(value * 2) then
            scores[dimension.key] = value
            if text(notes[dimension.key]) ~= "" then
                kept_notes[dimension.key] = text(notes[dimension.key])
            end
        end
    end
    return scores, kept_notes
end

-- The site's rule from scores to suggested stars (release-catalog.json suggestedStars): four stars when the mean and the named minimums are met,
-- otherwise the default. No rule here ever suggests five.
local function suggested_stars(rule, scores)
    local total, count = 0, 0
    for _, value in pairs(scores) do
        total = total + value
        count = count + 1
    end
    local four = rule.four
    if four ~= nil and count > 0 and total / count >= four.minimumMean then
        for key, minimum in pairs(four.minimumScores or {}) do
            if (scores[key] or 0) < minimum then
                return rule.default
            end
        end
        return 4
    end
    return rule.default
end

local function find_release(catalog, story)
    if story == "" then
        return nil
    end
    local found = Tool.get("papyrus_find_story")({story = story})
    if found.found and found.type == catalog.storyType then
        return found
    end
    return nil
end

Procedure {
    input = {
        subject = field.object{required = false, description = "The record the wake is about: kind Reference and its lineage id"},
        change = field.string{default = "", description = "accepted, from the wake"},
        what = field.string{default = "", description = "What changed, as the wake key names it"},
        story = field.string{default = "", description = "Unused: a Reference's wake names no Story"},
        stage = field.string{default = "", description = "Unused: a Reference's wake names no stage"},
        reference_id = field.string{default = "", description = "The Reference to catalogue when the run is started by hand"}
    },
    output = {
        summary = field.string{required = true},
        result = field.object{required = true},
        story = field.string{description = "The Release the Reference was catalogued under, when there is one"},
        run_outcome = field.string{description = "acted, or nothing when the Reference announces no release"},
        run_outcome_reason = field.string{description = "created, added_evidence, already_evidence, not_a_release or unidentified"}
    },
    function(input)
        local subject = input.subject or {}
        local reference_id = text(input.reference_id) ~= "" and text(input.reference_id) or text(subject.id)
        if reference_id == "" then
            error("no Reference to catalogue: the wake names no Reference and no reference_id was given")
        end
        local catalog = json.read(SKILL .. "/release-catalog.json")
        local scoring = json.read(SKILL .. "/scoring.json")
        local projection = json.read(SKILL .. "/projection.json")
        local sections = {}
        for _, key in ipairs(catalog.sections) do
            local declared = projection.urls.sections[key] or {}
            table.insert(sections, {key = key, label = declared.label, description = declared.description})
        end

        local decision = work_until_done_then_report(identifier, string.format([[
Catalogue the Reference %s for Shipped.

The site's data (answer only with what it names):
Identity fields: %s
Dates: %s
Sections a Release may be filed under: %s
Verdicts you may give: %s
Evidence kinds: %s
Classification dimensions: %s
Rating dimensions to score: %s

Return is_release and your reason. If it announces a release: identity (an object keyed by the identity fields), dates (an object keyed by the date
fields, YYYY-MM-DD, only dates the evidence states), section, verdict, evidence_kind, classification (an object keyed by each dimension that lists
values, holding one of its value keys), concepts (an object keyed by each dimension marked concepts, holding a list of accepted Concept node keys you
found with papyrus_search_concepts; never a Concept you did not find), scores and score_notes (objects keyed by rating dimension),
entities, title, summary and body as the skill says. same_release_story is the lineage id of an existing Release the knowledge base showed you that
is the same release (same maker, same thing, same version), or empty.
]], reference_id, json.encode(catalog.identity), json.encode(catalog.dates or {}), json.encode(sections), json.encode(catalog.agentVerdicts), json.encode(catalog.evidenceKinds),
            json.encode((catalog.classification or {}).dimensions or {}), json.encode(scoring.dimensions)))

        if not decision.is_release then
            return {summary = "Not a release: " .. text(decision.reason), result = {reference = reference_id, reason = text(decision.reason)},
                    run_outcome = "nothing", run_outcome_reason = "not_a_release"}
        end

        local identity, parts = {}, {}
        for _, field_spec in ipairs(catalog.identity) do
            local value = text(decision.identity[field_spec.key])
            identity[field_spec.key] = value
            if value ~= "" then
                table.insert(parts, value)
            end
        end
        local first, second = catalog.identity[1].key, catalog.identity[2].key
        if identity[first] == "" or identity[second] == "" then
            return {summary = "A release, but the Reference does not say who released what.", result = {reference = reference_id, identity = identity},
                    run_outcome = "nothing", run_outcome_reason = "unidentified"}
        end
        local section = text(decision.section)
        if not contains(catalog.sections, section) then
            error("the identifier chose the section " .. section .. ", which release-catalog.json does not list")
        end
        local verdict = contains(catalog.agentVerdicts, text(decision.verdict)) and text(decision.verdict) or catalog.agentVerdicts[1]
        local evidence_kind = contains(catalog.evidenceKinds, text(decision.evidence_kind)) and text(decision.evidence_kind) or catalog.evidenceKinds[1]
        local reference = Tool.get("papyrus_reference")({reference_id = reference_id, max_characters = 1})
        local evidence_row = {kind = evidence_kind, url = text(reference.sourceUri), check = "unchecked"}

        -- Dedupe: the identity slug finds a Release in any stage, drafts included; then the Release the knowledge base pointed to.
        local slug = slug_of(parts)
        local existing = find_release(catalog, slug) or find_release(catalog, slug .. "-release") or find_release(catalog, text(decision.same_release_story))

        if existing ~= nil then
            local front = json.decode(existing.frontMatterJson)
            local evidence = front.evidence or {}
            for _, row in ipairs(evidence) do
                if row.url == evidence_row.url then
                    Tool.get("papyrus_link_story_reference")({story = existing.lineageId, reference = reference_id, role = "cited", author_label = AUTHOR})
                    return {summary = "Already evidence on " .. existing.lineageId .. ".", story = existing.lineageId,
                            result = {reference = reference_id, story = existing.lineageId, slug = existing.slug},
                            run_outcome = "acted", run_outcome_reason = "already_evidence"}
                end
            end
            table.insert(evidence, evidence_row)
            front.evidence = evidence
            local upgraded = contains((catalog.agentVerdictMoves or {})[text(front.verdict)], verdict)
            if upgraded then
                front.verdict = verdict
                for key, value in pairs(allowed_dates(catalog, decision.dates)) do
                    if front[key] == nil or front[key] == "" then
                        front[key] = value
                    end
                end
            end
            Tool.get("papyrus_link_story_reference")({story = existing.lineageId, reference = reference_id, role = "cited", author_label = AUTHOR})
            local saved = Tool.get("papyrus_save_story_version")({story = existing.lineageId, body_markus = existing.bodyMarkus,
                reason = "Added evidence from " .. evidence_row.url .. (upgraded and ("; the verdict moves to " .. verdict) or ""),
                author_label = AUTHOR, front_matter_yaml = json.encode(front)})
            return {summary = "Added the Reference as evidence to " .. existing.lineageId .. ".", story = existing.lineageId,
                    result = {reference = reference_id, story = existing.lineageId, version = saved.versionId, verdictUpgraded = upgraded},
                    run_outcome = "acted", run_outcome_reason = "added_evidence"}
        end

        local scores, notes = allowed_scores(scoring, decision.scores, decision.score_notes)
        local front = {title = text(decision.title), verdict = verdict, evidence = {evidence_row}, scores = scores, scoreNotes = notes,
                       scoring = {by = "agent", label = "Agent's first pass, not yet checked"},
                       classification = allowed_classification(catalog, decision.classification),
                       entities = json.decode(json.encode(decision.entities))}
        for key, value in pairs(identity) do
            front[key] = value
        end
        for key, value in pairs(allowed_dates(catalog, decision.dates)) do
            front[key] = value
        end
        for _, field_spec in ipairs(catalog.identity) do
            if field_spec.entityKind ~= nil and identity[field_spec.key] ~= "" then
                local named = false
                for _, entity in ipairs(front.entities) do
                    if entity.kind == field_spec.entityKind and text(entity.name) == identity[field_spec.key] then
                        named = true
                    end
                end
                if not named then
                    table.insert(front.entities, 1, {kind = field_spec.entityKind, name = identity[field_spec.key]})
                end
            end
        end
        local free_slug = Tool.get("papyrus_find_story")({story = slug}).found and slug .. "-release" or slug
        local created = Tool.get("papyrus_create_story")({title = text(decision.title), section = section, author_label = AUTHOR, stage = catalog.stage,
            summary = text(decision.summary), based_on_references = reference_id, story_type = catalog.storyType})
        Tool.get("papyrus_set_story_slug")({story = created.lineageId, slug = free_slug, author_label = AUTHOR})
        local saved = Tool.get("papyrus_save_story_version")({story = created.lineageId, body_markus = text(decision.body),
            reason = "Release draft from " .. evidence_row.url, author_label = AUTHOR, front_matter_yaml = json.encode(front)})
        local tags = concept_names(catalog, decision.concepts)
        local tagged, untagged = {}, {}
        if #tags > 0 then
            local ok, outcome = pcall(function()
                return Tool.get("papyrus_link_concepts")({target_kind = "story", target = created.lineageId, concepts = tags, author_label = AUTHOR,
                    note = "Domain or modality, from the release cataloguer"})
            end)
            if ok then
                tagged = tags
            else
                untagged = {concepts = tags, error = tostring(outcome)}
            end
        end
        local stars = suggested_stars(catalog.suggestedStars, scores)
        Tool.get("papyrus_suggest_story_rating")({story = created.lineageId, stars = stars, author_label = AUTHOR})
        return {summary = "Created the Release draft " .. created.lineageId .. " (" .. free_slug .. "), suggested " .. stars .. " stars.",
                story = created.lineageId,
                result = {reference = reference_id, story = created.lineageId, version = saved.versionId, slug = free_slug, section = section,
                          verdict = verdict, suggestedStars = stars, conceptTags = tagged, conceptTagsRefused = untagged},
                run_outcome = "acted", run_outcome_reason = "created"}
    end
}
