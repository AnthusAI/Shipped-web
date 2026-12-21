Feature: Stories are addressed by id
  A Story lives at /<type base>/<id>/<slug>/. The id selects the page and the slug only decorates it,
  so a changed slug moves nothing and a draft has an address from its first day.

  Background:
    Given the Shipped site is built from the fixture content

  Scenario: The site asks Papyrus for id addresses
    Then the site addresses Stories by id

  Scenario: A Story is stored once, under its id, and its canonical link names the id and the slug
    Then the page "/open-weights/fixture-full-contract/" is stored under its id
    And that page's canonical link is the id address with the slug

  Scenario: The sitemap names the id address and never the slug-only address
    Then the sitemap lists the id address of "/open-weights/fixture-full-contract/"
    And the sitemap does not list "https://shipped.anth.us/open-weights/fixture-full-contract/"
