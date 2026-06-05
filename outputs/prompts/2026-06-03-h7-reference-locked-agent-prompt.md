# H7 Reference-Locked Agent Prompt

Created: 2026-06-03  
Target: Hypothesis #7  
Goal: Create a first-image concept for Wildberries using only project references, with zero invented worlds or misleading content.

## Attach These References

Main jar world:
- `data/references/real-photos/феи-финал.jpg`
- `data/references/real-photos/феи-локация-пустая.jpg`
- `data/references/real-photos/феи-наклейки.jpg`

Bottom miniatures:
- `data/references/real-photos/пираты-финал.jpg`
- `data/references/real-photos/космос-финал.jpg`
- `data/references/real-photos/подводный-финал-крупно.jpg`
- `data/references/real-photos/цирк-финал-полный.jpg`
- `data/references/real-photos/аэродром-финал.jpg`
- `data/references/real-photos/субмарина-финал.jpg`
- `data/references/real-photos/остров-капибар-финал.jpg`

## Prompt

```text
Create 1 marketplace hero image for Wildberries, portrait 3:4.

Critical instruction:
Use ONLY the attached references.
Do not invent any new world, character, prop, scene, environment detail, object shape, or decorative element.
Do not create a "similar style" illustration.
Do not reinterpret the references.
Do not generalize from the references.
If any part cannot be reproduced from the attached references, leave it out rather than inventing it.

This image must not mislead buyers.
Accuracy to the attached references is more important than beauty, polish, or creativity.

Task:
Make the first product image for a Wildberries listing for "Румбокс наклейки".

Composition:
1. Main object in the upper center: one large jar/terrarium.
2. The jar shape, lid, proportions, and bow must be based only on the attached empty-jar reference.
3. The content inside the jar must be based only on the attached "феи" references.
4. Do not replace the fairy-world content with new cats, new mushroom houses, new flowers, new rainbow elements, or simplified substitutes.
5. At the bottom, show exactly 7 miniatures in one row, fully visible, left to right:
   - Пираты
   - Космос
   - Подводный мир
   - Цирк
   - Аэродром
   - Субмарина
   - Остров капибар
6. Each miniature must clearly correspond to its own attached reference. Do not swap them. Do not merge them. Do not redesign them.

Text on the card:
- Top headline: РУМБОКС
- Subheadline: наклейки для творчества
- Top-left yellow circular badge: 750 НАКЛЕЕК
- Top-right small TikTok badge
- Bottom pink strip: ПИНЦЕТ В ПОДАРОК

Visual direction:
- light pastel blue background
- clean marketplace presentation
- readable Russian text
- high CTR layout, but no deception

Hard restrictions:
- no Chinese characters
- no WARNING text
- no MADE IN CHINA
- no barcode
- no QR code
- no watermark
- no extra text
- no duplicate text
- no extra worlds beyond the 8 referenced ones
- no fantasy additions
- no freehand reinterpretation
- no using the empty jar alone as a finished hero object without the real referenced world inside

If the model tends to improvise:
- stop improvising
- stay locked to attached references
- prefer omission over invention

Self-check before finalizing:
1. Does the large jar world match the attached "феи" references rather than a newly invented world?
2. Do all 7 miniatures match their attached references in the correct order?
3. Was any new visual content invented that is not present in the references?
4. Is the Russian text correct, especially "РУМБОКС"?
5. Would a buyer receiving the real product recognize these same worlds from the actual set?

If the answer to #3 is yes, regenerate more conservatively.
If the answer to #5 is no, regenerate more conservatively.
```

## Recommended Use

Use this prompt only in a workflow that supports attached image references.

Preferred instruction to the agent before the prompt:

```text
Reference-locked mode. Use attached refs only. Accuracy over creativity.
```
