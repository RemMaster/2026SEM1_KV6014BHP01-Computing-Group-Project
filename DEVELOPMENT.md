# DEVELOPMENT

## How to format the template files

Templates are formatted with djlint (dev dependency; settings in `[tool.djlint]`
in `pyproject.toml`: Jinja profile, 120-char lines, 4-space indent).

    uv run --group dev djlint templates --reformat   # format
    uv run --group dev djlint templates --check      # verify (0 files = clean)
    uv run python -m tests                           # confirm nothing broke

### Rules when writing templates

djlint never splits a line that contains a `{% ... %}` statement tag, so a line
like `{% extends "base.html" %}{% block body %}<a>...` stays unformatted forever.
Write statement tags on their own lines:

    {% extends "base.html" %}
    {% block body %}
        <section class="panel">
            ...
        </section>
    {% endblock %}

- `{% if %}`, `{% for %}`, `{% set %}`, `{% include %}`, `{% else %}`, `{% elif %}`,
  `{% endif %}` etc. go on their own line unless the whole line stays under
  120 characters anyway.
- Inline constructs are fine and are kept as-is: `<title>{% block title %}Eventcrew{% endblock %}</title>`.
- Never put statement tags on lines that embed them inside an HTML attribute,
  e.g. `class="tag status {% if x %}status-completed{% endif %}"` — write such
  tags inline inside the attribute; djlint leaves those lines untouched.
- djlint preserves `<textarea>` contents automatically (the `{{ me.cv }}`
  expression must stay directly between the tags).
- `<p class="preserve-lines">` renders with `white-space: pre-wrap`, so any
  newline djlint inserts inside it becomes a visible line break. Keep each
  element on one line (under 120 chars) or wrap it in `{# djlint:off #}` /
  `{# djlint:on #}`.
