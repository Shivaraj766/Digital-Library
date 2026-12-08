# Digital Library workspace

One repository contains the website, shared backend, AI service and native mobile client.

```text
DigitalLibraryProject/
├── Digital-Library/         # Next.js website and shared API gateway
├── Chitti-AI/               # FastAPI, Ollama and document RAG service
└── Digital-Library-Mobile/  # Native Flutter Android/iOS application
```

Use each project's README for its setup and commands:

- [Website and shared API](Digital-Library/README.md)
- [Chitti AI](Chitti-AI/README.md)
- [Flutter mobile app](Digital-Library-Mobile/README.md)

Run project commands from their respective directories. Existing local environment
files, user documents, model weights, caches and build output remain ignored.
No backend, database or Supabase project was duplicated by consolidation.

All three original commit histories are preserved on `main`. The repository uses
`https://github.com/Shivaraj766/Digital-Library.git` as `origin`.
See [consolidation details](MONOREPO.md) for verification and Git commands.

For a future website deployment, select `Digital-Library` as the deployment root
directory. No hosting settings or production infrastructure were changed here.
