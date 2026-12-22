Feature: The home page features Stories first and lists Releases as a ledger
  Editorial Stories lead the home page in the same age-and-quality layout Machines on Machines uses: the editors' ratings decide how large a Story is
  drawn and for how long, ranking only sorts, and Sections are ordered by their recent content. The Releases follow below as a compact, table-like
  ledger that looks nothing like a Story card. The page never prints a star rating or an automatic-acceptance label.

  Background:
    Given the Shipped site is built from the fixture content
    When I open the page "/"

  Scenario: The page has Machines on Machines' composition in Shipped's look
    Then the page contains "papyrus-top"
    And the page shows "Fixture story: guard models now name their parents" before "Readers vote on what goes on this map"
    And the page shows "Readers vote on what goes on this map" before "Latest posts"
    And the page shows "Latest posts" before "More Open weights"
    And the page contains "parcel-ground"

  Scenario: The home page links to the Posts page only from the Latest posts panel
    Then the page does not contain "type:post"
    And the page contains "All posts"

  Scenario: The other index pages have the same layout
    When I open the page "/stories/"
    Then the page contains "papyrus-top-lead"
    And the page contains "papyrus-group-title"
    When I open the page "/posts/"
    Then the page contains "papyrus-layout"
    When I open the page "/decisions/"
    Then the page shows "Fixture story: guard models now name their parents" before "Clusters across Shipped"
    And the page shows "Clusters across Shipped" before "Latest signals in Decisions in the wild"

  Scenario: Stories come before the Release ledger
    Then the page shows "From the editors" before "Release ledger"
    And the page shows "Release ledger" before "The map this week"

  Scenario: Stories are grouped by Section in the shared prominence layout
    Then the page contains "papyrus-group"
    And the page contains "data-section"

  Scenario: Releases are a ledger of dated, stamped rows with maker and section
    Then the page contains "ledger-head"
    And the page contains "ledger-date"
    And the page contains "ledger-status"
    And the page contains "ledger-maker"
    And the page contains "ledger-section"
    And the page contains 4 release ledger rows
    And the release ledger holds no story cards

  Scenario: The ledger keeps the links the Release lists had
    Then the page contains "Every release"
    And the page contains "/new/"
    And the page contains "/roundup/"
    And the page contains "front-weekly-heading"

  Scenario: The home page shows prominence only as layout
    Then the page does not contain "star rating"
    And the page does not contain "accepted automatically"
    And the page does not contain "data-stars"
