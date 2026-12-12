import io
import json
import re
from contextlib import redirect_stdout
from pathlib import Path

import yaml
from behave import then

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIRECTORY = REPOSITORY_ROOT / "papyrus-site-agents"
SKILL_DIRECTORY = REPOSITORY_ROOT / ".claude" / "skills" / "release-catalog"
PROCEDURE_REGISTRY = REPOSITORY_ROOT / "papyrus-site-procedures.json"
RUNG_ORDER = ["off", "observe", "propose", "draft"]


def _definition(agent_id):
    return yaml.safe_load((AGENTS_DIRECTORY / f"{agent_id}.yaml").read_text(encoding="utf-8"))


def _procedure_source(procedure_key):
    registry = json.loads(PROCEDURE_REGISTRY.read_text(encoding="utf-8"))
    return (REPOSITORY_ROOT / registry["procedures"][procedure_key]).read_text(encoding="utf-8")


def _catalogue(context):
    return json.loads((context.static_directory / "release-catalog.json").read_text(encoding="utf-8"))


@then("the agent definitions in papyrus-site-agents are valid")
def definitions_valid(context):
    from papyrus_content.agent_definitions.cli import validate_command

    output = io.StringIO()
    with redirect_stdout(output):
        status = validate_command(["--dir", str(AGENTS_DIRECTORY)])
    assert status == 0, output.getvalue()


@then('the definition "{agent_id}" runs the procedure "{procedure_key}", which papyrus-site-procedures.json registers')
def definition_procedure(context, agent_id, procedure_key):
    assert _definition(agent_id)["procedure"] == procedure_key
    source = _procedure_source(procedure_key)
    assert f"-- papyrus-procedure-kind: {procedure_key}" in source


@then('the definition "{agent_id}" listens only for Reference "{change}" in the corpus "{corpus}"')
def definition_wakes(context, agent_id, change, corpus):
    wakes = _definition(agent_id)["wakes"]
    assert set(wakes) == {"changes"}, wakes
    assert wakes["changes"] == [{"kind": "Reference", "change": change, "filter": {"corpusId": corpus}}], wakes


@then('the operations of "{agent_id}" are exactly the gated operations of the tools the procedure calls')
def operations_exact(context, agent_id):
    from papyrus_newsroom.tactus_tools import STORY_WRITE_OPERATIONS

    definition = _definition(agent_id)
    source = _procedure_source(definition["procedure"])
    called = set(re.findall(r'Tool\.get\("([a-z_]+)"\)', source)) | set(re.findall(r'"(papyrus_[a-z_]+)"', source))
    gated = {STORY_WRITE_OPERATIONS[tool] for tool in called if tool in STORY_WRITE_OPERATIONS}
    assert set(definition["operations"]) == gated, (sorted(definition["operations"]), sorted(gated))


@then('no operation of "{agent_id}" needs a rung above "{rung}"')
def operations_at_most(context, agent_id, rung):
    for operation, needed in _definition(agent_id)["operations"].items():
        assert RUNG_ORDER.index(needed) <= RUNG_ORDER.index(rung), (operation, needed)


@then("the skill folder's release-catalog.json, scoring.json and projection.json are the files in web")
def skill_links(context):
    for name in ("release-catalog.json", "scoring.json", "projection.json"):
        linked = SKILL_DIRECTORY / name
        assert linked.is_symlink(), f"{linked} must link to web/{name}, so the site's data has one copy"
        assert linked.resolve() == (context.static_directory / name).resolve(), linked.resolve()


@then("the release catalogue names the Story type release and only sections the site declares")
def release_catalogue_sections(context):
    catalogue = _catalogue(context)
    assert catalogue["storyType"] == "release"
    assert catalogue["storyType"] in context.projection_settings["storyTypes"]["types"]
    declared = set(context.projection_settings["urls"]["sections"])
    assert catalogue["sections"] and set(catalogue["sections"]) <= declared, catalogue["sections"]
    assert set(catalogue["agentVerdicts"]) <= set(context.scoring["verdicts"]) and "verified" not in catalogue["agentVerdicts"]
    assert {field["key"] for field in catalogue["identity"]} and len(catalogue["identity"]) >= 2


@then("every classification dimension in the release catalogue lists its own values, or is answered with Concept tags")
def release_catalogue_dimensions(context):
    dimensions = _catalogue(context)["classification"]["dimensions"]
    keys = [dimension["key"] for dimension in dimensions]
    assert len(keys) == len(set(keys)), keys
    for dimension in dimensions:
        if dimension.get("concepts") is True:
            assert "values" not in dimension, f"{dimension['key']} is answered with Concept tags, so it lists no values"
            continue
        values = [value["key"] for value in dimension["values"]]
        assert values and len(values) == len(set(values)), dimension


@then("the procedure names no section, verdict, identity field, date, dimension or value of its own")
def procedure_names_no_data(context):
    source = _procedure_source("shipped.release.catalog")
    catalogue = _catalogue(context)
    words = set(context.projection_settings["urls"]["sections"]) | set(context.scoring["verdicts"])
    for dimension in catalogue["classification"]["dimensions"]:
        words |= {dimension["key"], *(value["key"] for value in dimension.get("values", []))}
    words |= {field["key"] for field in catalogue["identity"]} | {field["key"] for field in catalogue.get("dates", [])}
    words |= {dimension["key"] for dimension in context.scoring["dimensions"]}
    named = sorted(word for word in words if re.search(rf'"{re.escape(word)}"', source))
    assert not named, f"the procedure names site data itself: {named}"


@then("every registered procedure builds its registration plan with its skill files, as the deploy's seed-required step does")
def registration_plans(context):
    from papyrus_content.site_procedures import registration_plan

    registry = json.loads(PROCEDURE_REGISTRY.read_text(encoding="utf-8"))
    for procedure_key, relative_path in registry["procedures"].items():
        plan = registration_plan(REPOSITORY_ROOT / relative_path, root=REPOSITORY_ROOT, procedure_key=procedure_key)
        names = [path for path, _body in plan["skills"]]
        assert ".claude/skills/release-catalog/SKILL.md" in names and ".claude/skills/release-catalog/release-catalog.json" in names, names
