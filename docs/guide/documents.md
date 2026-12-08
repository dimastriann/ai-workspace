# Documents

Documents feed retrieval-augmented chat: every upload is stored, parsed, chunked, and
made searchable inside its workspace.

![Documents page with folders and a knowledge base](../assets/screenshots/documents.png)

## Upload

Use **Click or drag & drop** on the Documents page, or drag files onto the page.

![Upload dialog with a project target and conversion options](../assets/screenshots/upload-modal.png)

The upload dialog offers:

| Option | Behaviour |
|---|---|
| **Project (optional)** | Links the document to a chat project. Project-only-memory chats can then retrieve it |
| **After upload** | Keep the original only, or convert to **Markdown**, **JSON**, or both |
| **Include images** | Extracts embedded images into the conversion artifacts |

Rules enforced by the API:

- Extensions must be in `ALLOWED_UPLOAD_EXTENSIONS` (PDF, Markdown, CSV, text, JSON,
  YAML, and common code files by default).
- Size is capped by `MAX_UPLOAD_MB` (25 MB by default).
- The original file is always kept, even when you convert.

## Folders

- Create folders with **New folder**; nest them with the parent selector.
- Select a folder in the tree to filter the table; **All documents** shows everything.
- Move a document from its row menu; delete a folder with contents by moving them to the
  parent (the API rejects destructive deletes with `409` unless a strategy is chosen).

## Statuses and retrieval

| Status | Meaning |
|---|---|
| `processing` | Queued or being parsed by the worker |
| `completed` | Chunks stored; retrieval can find it |
| `error` | Parsing failed (corrupt file or unsupported internals) |

The **Chunks** column shows how many retrieval chunks were produced. Retrieval uses
Postgres full-text search by default. With `features.vector_rag` enabled, chunks are also
embedded into Qdrant (see [Semantic index](administration.md#semantic-index)).

## Conversion

Choosing a conversion queues a worker job. When it completes, the row menu exposes:

- **Download Markdown** — a `.md` rendering of the document.
- **Download JSON** — structured output.
- **Download Markdown + images** — a ZIP with `document.md`, `document.json`, and an
  `assets/` folder.

Conversion is best-effort for complex PDFs with the built-in converter. You can opt into
**Docling** for higher-fidelity Markdown:

```bash
docker compose --profile docling up -d
# .env: DOCLING_URL=http://docling:5001 (optionally DOCLING_API_KEY)
```

Then enable `features.docling` in Settings. When it is on and reachable, PDF and DOCX
files are converted through docling-serve (text-output conversions without image
extraction). Any failure falls back to the local converter automatically, so conversions
never fail because of Docling.

## Deleting

Deleting a document removes its metadata, chunks, stored file, conversion artifacts, and
its points in the semantic index. The action is audited.
