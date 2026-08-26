# mercari_bot

Console assistant that takes a plain-language shopping request, searches Mercari Japan
(jp.mercari.com), and returns the 3 best-matching listings (name, price, condition, URL).

## Run

```
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # set OPENAI_API_KEY
python -m mercari_bot
```

## Test

```
pytest
```

## Design Choices

- Two OpenAI tools instead of one fetch+parse call: `mercari_web_search` fetches a page
  and returns a `page_id`; `mercari_parse_page` parses it into structured products. This
  keeps raw HTML out of the model's context - only the small `page_id` handle round-trips
  through the conversation.
- Playwright, not  raw requests: jp.mercari.com site's search
  results are rendered client-side after page load, not present in the initial HTML. A plain
  HTTP GET returns an empty skeleton, so the page is rendered with a real headless browser
  instead. 
- DOM parsing over an internal API: jp.mercari.com's search data comes from an
  undocumented endpoint that signs requests to mimic the mobile app. Replicating that
  signing would mean forging credentials the site didn't intend for third-party use, so the
  bot parses the rendered page's HTML instead - slower, but stays on legitimate ground.
- Tool argument schemas are Pydantic models (`tools.py`), not hand-written JSON schema
  dicts: the schema sent to OpenAI and the validation applied to incoming tool-call
  arguments are generated from the same model, so they can't drift apart.
- Constants centralized in `constants.py`: prompts, regexes, defaults, and tool
  descriptions live in one place rather than scattered across the modules that use them.

