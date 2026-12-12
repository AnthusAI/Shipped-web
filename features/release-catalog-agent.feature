Feature: The release cataloguing agent
  Each Reference accepted into Shipped's corpus wakes the agent shipped-release-catalog. Its procedure, shipped.release.catalog, decides whether the
  Reference announces a release and which one, finds whether that release is already catalogued by one slug lookup on its identity (drafts included)
  and the knowledge base, and either adds the Reference as evidence to that Release or creates a Release draft with suggested stars. It never
  publishes. What it may answer (the sections, verdicts, identity fields, classification dimensions and the stars rule) is Shipped's data in
  web/release-catalog.json and web/scoring.json, which the procedure reads at run time through the release-catalog skill folder.

  Scenario: The definition is valid and names a registered procedure
    Then the agent definitions in papyrus-site-agents are valid
    And the definition "shipped-release-catalog" runs the procedure "shipped.release.catalog", which papyrus-site-procedures.json registers
    And every registered procedure builds its registration plan with its skill files, as the deploy's seed-required step does

  Scenario: The agent wakes only on an accepted Reference in Shipped's corpus
    Then the definition "shipped-release-catalog" listens only for Reference "accepted" in the corpus "knowledge-corpus-shipped"

  Scenario: The definition lists exactly the operations the procedure calls, and none publishes
    Then the operations of "shipped-release-catalog" are exactly the gated operations of the tools the procedure calls
    And no operation of "shipped-release-catalog" needs a rung above "draft"

  Scenario: The release catalogue is site data the procedure reads through the skill folder
    Then the skill folder's release-catalog.json, scoring.json and projection.json are the files in web
    And the release catalogue names the Story type release and only sections the site declares
    And every classification dimension in the release catalogue lists its own values, or is answered with Concept tags
    And the procedure names no section, verdict, identity field, date, dimension or value of its own
