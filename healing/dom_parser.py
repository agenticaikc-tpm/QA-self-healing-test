# healing/dom_parser.py

"""
DOM Parser — extracts candidate elements from the page
and parses CSS selectors to understand what was intended.
"""

import re


def parse_selector(selector):
    """
    Parse a CSS selector string into a structured dict
    describing what the test was looking for.

    Returns:
        dict with keys: tag, id, classes, attributes, text
    """
    result = {
        "tag": None,
        "id": None,
        "classes": [],
        "attributes": {},
        "text": None,
    }

    # Extract ID: #someId
    id_match = re.search(r"#([\w-]+)", selector)
    if id_match:
        result["id"] = id_match.group(1)

    # Extract classes: .className
    class_matches = re.findall(r"\.([\w-]+)", selector)
    if class_matches:
        result["classes"] = class_matches

    # Extract tag name (appears at the start, before #.[)
    tag_match = re.match(r"^([a-zA-Z][\w-]*)", selector)
    if tag_match:
        result["tag"] = tag_match.group(1)

    # Extract attribute selectors: [attr='value']
    attr_matches = re.findall(
        r"\[([^\]=]+)=['\"]?([^'\"\]]*)['\"]?\]",
        selector
    )
    for attr, val in attr_matches:
        result["attributes"][attr] = val

    # Extract text pseudo: :has-text("...")
    text_match = re.search(
        r':has-text\(["\'](.+?)["\']\)', selector
    )
    if text_match:
        result["text"] = text_match.group(1)

    # Extract label[for='...'] pattern
    for_match = re.search(
        r'\[for=["\'](.+?)["\']\]', selector
    )
    if for_match:
        result["attributes"]["for"] = for_match.group(1)

    return result


def get_all_elements(page):
    """
    Scan the page DOM and return a list of candidate
    elements with their properties for healing comparison.

    Each candidate dict contains:
      - tag: element tag name
      - id: element id (or None)
      - classes: list of CSS classes
      - attributes: dict of all attributes
      - text: visible text content
      - css_selector: a working CSS selector for this element
      - xpath: XPath selector for this element
    """
    # JavaScript to extract all interactable elements
    candidates = page.evaluate("""() => {
        const selectors = [
            'input', 'button', 'textarea', 'select',
            'a', 'label', '[role="button"]',
            '[role="checkbox"]', '[role="radio"]',
            '[role="tab"]', '[role="link"]',
            '[data-testid]', '[onclick]',
            'span.rc-tree-checkbox',
            '.form-control', '.form-check-label',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'p', 'div[id]', 'span[id]',
        ];

        const seen = new Set();
        const results = [];

        for (const sel of selectors) {
            const elements = document.querySelectorAll(sel);
            for (const el of elements) {
                // Avoid duplicates
                if (seen.has(el)) continue;
                seen.add(el);

                const tag = el.tagName.toLowerCase();
                const id = el.id || null;
                const classes = Array.from(el.classList);
                const text = (el.innerText || el.textContent || '')
                    .trim().substring(0, 200);

                // Collect all attributes
                const attrs = {};
                for (const attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }

                // Build a CSS selector
                let css = tag;
                if (id) {
                    css = '#' + id;
                } else if (classes.length > 0) {
                    css = tag + '.' + classes.join('.');
                }

                // Build an XPath
                let xpath = '';
                if (id) {
                    xpath = `//${tag}[@id="${id}"]`;
                } else if (attrs['name']) {
                    xpath = `//${tag}[@name="${attrs['name']}"]`;
                } else {
                    // Positional XPath
                    const parent = el.parentElement;
                    if (parent) {
                        const siblings = Array.from(
                            parent.children
                        ).filter(c => c.tagName === el.tagName);
                        const idx = siblings.indexOf(el) + 1;
                        xpath = `//${tag}[${idx}]`;
                    } else {
                        xpath = `//${tag}`;
                    }
                }

                results.push({
                    tag: tag,
                    id: id,
                    classes: classes,
                    attributes: attrs,
                    text: text,
                    css_selector: css,
                    xpath: xpath,
                });
            }
        }
        return results;
    }""")

    return candidates


def collect_dom_elements(page):
    """
    Legacy function — collects basic DOM elements.
    Kept for backward compatibility.
    """
    candidates = []

    selectors = [
        "input",
        "button",
        "textarea",
        "select"
    ]

    for selector in selectors:

        elements = page.locator(selector)

        count = elements.count()

        for i in range(count):

            try:
                element = elements.nth(i)

                element_id = element.get_attribute("id")
                element_name = element.get_attribute("name")
                placeholder = element.get_attribute("placeholder")

                if element_id:
                    candidates.append({
                        "locator": f"#{element_id}",
                        "value": element_id
                    })

                if element_name:
                    candidates.append({
                        "locator": f"[name='{element_name}']",
                        "value": element_name
                    })

                if placeholder:
                    candidates.append({
                        "locator": f"[placeholder='{placeholder}']",
                        "value": placeholder
                    })

            except Exception:
                pass

    return candidates