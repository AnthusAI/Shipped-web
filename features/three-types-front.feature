Feature: The front and index pages show Releases, Articles and Posts together
  Stories lead the front and the Releases follow in a ledger (see home-stories-first.feature). The lead says which type it is, in plain words; the sections under it hold
  Articles and a panel of its own holds the Posts.
  No public page prints a star rating.

  Background:
    Given the Shipped site is built from the fixture content

  Scenario: The front lists Releases, Articles and Posts, each in its own place
    When I open the page "/"
    Then the page contains "Release ledger"
    And the page contains "ledger-status"
    And the page shows "Article / Decisions in the wild" before "Latest posts"
    And the page shows "Latest posts" before "Release ledger"

  Scenario: The front keeps the knowledge-base components
    When I open the page "/"
    Then the page contains "The map this week"
    And the page contains "front-table-h"
    And the page contains "Rising concepts"
    And the page contains "reader-freshness"
    And the page contains "board-reader"

  Scenario: The board lists all three types and labels each row
    When I open the page "/new/"
    Then the page contains "type-label-release"
    And the page contains "type-label-article"
    And the page contains "type-label-post"

  Scenario: The posts index lists the Posts
    When I open the page "/posts/"
    Then the page contains "Fixture post: what we are watching this week"

  Scenario: A Post is not drawn as a signal page
    When I open the page "/posts/fixture-post-watching/"
    Then the page does not contain "Primary evidence"
    And the page does not contain "status-stamp"

  Scenario: Public pages print no star rating
    Then no projected page contains "star rating"
    And no projected page contains "accepted automatically"
