Feature: Shipped has three Story types
  A Release is a catalogue entry for one release: a model, a product or a feature, with its maker, verdict and evidence. An Article is commentary
  and a Post is a short note. The types are Shipped's data in web/projection.json, so the newsroom offers them and the projector builds their pages.
  A Release filed in one of Shipped's sections keeps that section's address, so turning a signal into a Release moves no page.

  Background:
    Given the Shipped site is built from the fixture content

  Scenario: The newsroom offers Release, Article and Post
    Then the site's Story types are release, article and post

  Scenario: A Release keeps its section address and renders as a signal
    When I open the page "/open-weights/fixture-full-contract/"
    Then the page contains "Primary evidence"
    And the page contains "Ratings"

  Scenario: A Release is listed on the board like any signal
    When I open the page "/new/"
    Then the page contains "fixture-full-contract"
