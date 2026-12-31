# arXiv API via `tr` (Iran-blocked on Mac)

**Date:** 2026-12-31  
**Why:** arXiv API is key-less but unreachable from Iran/Mac; `tr` can reach it.

**Direct PDFs work from the Mac:** `curl -sSL https://arxiv.org/pdf/<id>` returns `HTTP/2 200`, `application/pdf`. Only API calls (`export.arxiv.org/api/query`) need `tr`.

## Fetched

- Manual: `ssh tr 'curl -sSL https://info.arxiv.org/help/api/user-manual.html -o /tmp/arxiv-api-manual.html'`
- Local copies:
  - `/Users/farzam/.hermes/cache/scratch/arxiv-api-manual.html`
  - `/Users/farzam/.hermes/cache/scratch/arxiv-api-manual.txt`
- Test query from `tr` succeeded:
  `https://export.arxiv.org/api/query?search_query=all:load+balancing&start=0&max_results=2`

## Working recipe

```bash
ssh tr 'curl -sS --max-time 30 "https://export.arxiv.org/api/query?search_query=all:load+balancing&start=0&max_results=20&sortBy=submittedDate&sortOrder=descending" -o /tmp/arxiv.xml'
scp tr:/tmp/arxiv.xml /Users/farzam/.hermes/cache/scratch/arxiv.xml
python3 - <<'PY'
import xml.etree.ElementTree as ET
root = ET.parse('/Users/farzam/.hermes/cache/scratch/arxiv.xml').getroot()
ns = {'a': 'http://www.w3.org/2005/Atom'}
for e in root.findall('a:entry', ns):
    print(e.find('a:title', ns).text.strip().replace('\n', ' '),
          e.find('a:id', ns).text.strip())
PY
```

## Query syntax notes

- Base: `http://export.arxiv.org/api/query` (HTTPS works too).
- Params: `search_query`, `id_list`, `start` (0-based offset), `max_results`, `sortBy` (`relevance`, `lastUpdatedDate`, `submittedDate`), `sortOrder` (`ascending`, `descending`).
- Boolean: `AND`, `OR`, `ANDNOT`; field prefixes such as `ti:`, `au:`, `all:`; exact phrase in quotes.
- Response is Atom 1.0 XML; errors are also Atom XML.
