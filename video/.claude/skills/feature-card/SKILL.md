---
name: feature-card
description: Use before writing any Testkube video script. Finds the Testkube feature the ticket is about, reads its docs page, and saves the four-line feature card as card.md. The script is written from the card.
---

# Feature card

Testkube is the anchor of every video. First the feature and what it does. Then how it answers the ticket's question. The script follows the card.

## Steps

1. Name the Testkube feature the ticket is about. Use the name the Testkube dashboard uses, such as Kubernetes Triggers.
2. Find its docs page on docs.testkube.io. Use a docs link from the ticket if it has one. Otherwise search for the page. Never build a docs URL from memory.
3. Open the page with WebFetch and read it.
4. Write card.md in this folder, with these four lines:

       **Testkube feature:** <name> · <docs page URL>
       **What it does:** <one plain sentence that the docs page backs>
       **The ask:** <the ticket's question in plain words>. <Which part of the feature answers it. Any condition it depends on. Any part it does not cover.>
       **See it:** <what the terminal shots show, one short phrase per shot>

5. Write the script from the card. The first shot asks the question on the ask line. The middle shots show what the feature does. The last shot says what the viewer can now do.

## Rules

- Every claim on the card is backed by the docs page or the ticket.
- The card follows the Words rules in CLAUDE.md.
- If no docs page fits, write "No docs page found" on the first line and use only the ticket.
