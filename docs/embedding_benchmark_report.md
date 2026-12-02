# Local Embedding Benchmark

This report is generated from live Djinni vacancy data and the five active CV profiles. It is an evaluation artifact only; no database or API state is modified.

- Vacancies: 15 (3 per provisional profile bucket)
- CVs: 5
- Aggregation: for each vacancy chunk, maximum cosine similarity over CV chunks; final score is the mean of those maxima.
- Gold labels: provisional semantic buckets generated from vacancy text keyword evidence and must be human-validated before using the result as a release gate.

## Evaluation set

| Vacancy | Provisional gold profile |
|---|---|
| #117 — Senior Backend Developer (Go) / Staff Engineer / AI Infrastructure / Agentic Systems | `agentic-ai-engineer` |
| #92 — Senior/Lead Data Engineer IRC309591 | `ml-engineer` |
| #83 — Founding Product Engineer | `agentic-ai-engineer` |
| #81 — Senior AI Platform Engineer | `ai-platform-inference` |
| #64 — Software Engineer (Middle) | `rag-ai-data-engineer` |
| #54 — Data Scientist | `ml-engineer` |
| #51 — Platform Engineer | `ai-platform-inference` |
| #50 — Junior Platform Engineer | `ai-platform-inference` |
| #39 — Forward Deployed Engineer | `agentic-ai-engineer` |
| #30 — Software Engineering Lead | `ai-engineer` |
| #27 — Senior Python Developer TEST VACANCY | `ai-engineer` |
| #23 — Senior Data Engineer / Data Analyst | `ml-engineer` |
| #20 — Senior .Net Engineer (Graph Database) | `rag-ai-data-engineer` |
| #13 — SEO / AEO Specialist (AI Search, FinTech) | `rag-ai-data-engineer` |
| #5 — Full Stack Software Developer (React/TypeScript + Python/Node.js) | `ai-engineer` |

## Model comparison

| Model | Dimensions | Batch embedding seconds | Recall@1 | Recall@3 | MRR |
|---|---:|---:|---:|---:|---:|
| `qwen3-embedding:0.6b` | 1024 | 114.70 | 0.533 | 0.800 | 0.702 |
| `nomic-embed-text:latest` | 768 | 27.73 | 0.533 | 0.800 | 0.680 |
| `mxbai-embed-large:latest` | 1024 | 46.13 | 0.467 | 0.933 | 0.683 |

## Rankings by model

### `qwen3-embedding:0.6b`

- #117 Senior Backend Developer (Go) / Staff Engineer / AI Infrastructure / Agentic Systems: agentic-ai-engineer > ai-platform-inference > ai-engineer > rag-ai-data-engineer > ml-engineer
- #92 Senior/Lead Data Engineer IRC309591: ml-engineer > rag-ai-data-engineer > ai-platform-inference > agentic-ai-engineer > ai-engineer
- #83 Founding Product Engineer: rag-ai-data-engineer > ai-platform-inference > ai-engineer > agentic-ai-engineer > ml-engineer
- #81 Senior AI Platform Engineer: ai-platform-inference > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer > ml-engineer
- #64 Software Engineer (Middle): rag-ai-data-engineer > ai-engineer > ml-engineer > ai-platform-inference > agentic-ai-engineer
- #54 Data Scientist: ml-engineer > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer > ai-platform-inference
- #51 Platform Engineer: rag-ai-data-engineer > agentic-ai-engineer > ai-platform-inference > ml-engineer > ai-engineer
- #50 Junior Platform Engineer: ml-engineer > agentic-ai-engineer > rag-ai-data-engineer > ai-engineer > ai-platform-inference
- #39 Forward Deployed Engineer: agentic-ai-engineer > ai-platform-inference > rag-ai-data-engineer > ai-engineer > ml-engineer
- #30 Software Engineering Lead: ml-engineer > agentic-ai-engineer > rag-ai-data-engineer > ai-engineer > ai-platform-inference
- #27 Senior Python Developer TEST VACANCY: ai-platform-inference > ai-engineer > ml-engineer > rag-ai-data-engineer > agentic-ai-engineer
- #23 Senior Data Engineer / Data Analyst: ml-engineer > ai-engineer > ai-platform-inference > rag-ai-data-engineer > agentic-ai-engineer
- #20 Senior .Net Engineer (Graph Database): ml-engineer > rag-ai-data-engineer > agentic-ai-engineer > ai-engineer > ai-platform-inference
- #13 SEO / AEO Specialist (AI Search, FinTech): rag-ai-data-engineer > ai-engineer > ai-platform-inference > agentic-ai-engineer > ml-engineer
- #5 Full Stack Software Developer (React/TypeScript + Python/Node.js): agentic-ai-engineer > ai-engineer > ml-engineer > rag-ai-data-engineer > ai-platform-inference

### `nomic-embed-text:latest`

- #117 Senior Backend Developer (Go) / Staff Engineer / AI Infrastructure / Agentic Systems: ai-platform-inference > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer > ml-engineer
- #92 Senior/Lead Data Engineer IRC309591: ml-engineer > ai-engineer > ai-platform-inference > rag-ai-data-engineer > agentic-ai-engineer
- #83 Founding Product Engineer: ai-engineer > ai-platform-inference > agentic-ai-engineer > ml-engineer > rag-ai-data-engineer
- #81 Senior AI Platform Engineer: ai-platform-inference > ai-engineer > agentic-ai-engineer > ml-engineer > rag-ai-data-engineer
- #64 Software Engineer (Middle): rag-ai-data-engineer > ai-engineer > ml-engineer > ai-platform-inference > agentic-ai-engineer
- #54 Data Scientist: ml-engineer > ai-engineer > rag-ai-data-engineer > agentic-ai-engineer > ai-platform-inference
- #51 Platform Engineer: ai-platform-inference > ai-engineer > ml-engineer > rag-ai-data-engineer > agentic-ai-engineer
- #50 Junior Platform Engineer: ai-engineer > ml-engineer > ai-platform-inference > agentic-ai-engineer > rag-ai-data-engineer
- #39 Forward Deployed Engineer: ai-engineer > ai-platform-inference > rag-ai-data-engineer > agentic-ai-engineer > ml-engineer
- #30 Software Engineering Lead: ml-engineer > ai-engineer > rag-ai-data-engineer > agentic-ai-engineer > ai-platform-inference
- #27 Senior Python Developer TEST VACANCY: ml-engineer > ai-platform-inference > rag-ai-data-engineer > ai-engineer > agentic-ai-engineer
- #23 Senior Data Engineer / Data Analyst: ml-engineer > ai-platform-inference > rag-ai-data-engineer > ai-engineer > agentic-ai-engineer
- #20 Senior .Net Engineer (Graph Database): ml-engineer > ai-engineer > ai-platform-inference > agentic-ai-engineer > rag-ai-data-engineer
- #13 SEO / AEO Specialist (AI Search, FinTech): rag-ai-data-engineer > ai-engineer > ai-platform-inference > ml-engineer > agentic-ai-engineer
- #5 Full Stack Software Developer (React/TypeScript + Python/Node.js): ai-engineer > ml-engineer > ai-platform-inference > rag-ai-data-engineer > agentic-ai-engineer

### `mxbai-embed-large:latest`

- #117 Senior Backend Developer (Go) / Staff Engineer / AI Infrastructure / Agentic Systems: ai-platform-inference > ai-engineer > rag-ai-data-engineer > agentic-ai-engineer > ml-engineer
- #92 Senior/Lead Data Engineer IRC309591: ai-platform-inference > ml-engineer > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer
- #83 Founding Product Engineer: ai-engineer > agentic-ai-engineer > ai-platform-inference > ml-engineer > rag-ai-data-engineer
- #81 Senior AI Platform Engineer: ai-platform-inference > agentic-ai-engineer > ai-engineer > rag-ai-data-engineer > ml-engineer
- #64 Software Engineer (Middle): rag-ai-data-engineer > ai-engineer > ml-engineer > ai-platform-inference > agentic-ai-engineer
- #54 Data Scientist: ml-engineer > ai-engineer > rag-ai-data-engineer > agentic-ai-engineer > ai-platform-inference
- #51 Platform Engineer: ai-platform-inference > ml-engineer > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer
- #50 Junior Platform Engineer: ml-engineer > ai-engineer > ai-platform-inference > agentic-ai-engineer > rag-ai-data-engineer
- #39 Forward Deployed Engineer: ai-platform-inference > ai-engineer > agentic-ai-engineer > ml-engineer > rag-ai-data-engineer
- #30 Software Engineering Lead: ml-engineer > ai-engineer > agentic-ai-engineer > rag-ai-data-engineer > ai-platform-inference
- #27 Senior Python Developer TEST VACANCY: rag-ai-data-engineer > ai-engineer > ai-platform-inference > ml-engineer > agentic-ai-engineer
- #23 Senior Data Engineer / Data Analyst: ml-engineer > ai-platform-inference > rag-ai-data-engineer > ai-engineer > agentic-ai-engineer
- #20 Senior .Net Engineer (Graph Database): ai-platform-inference > ml-engineer > rag-ai-data-engineer > agentic-ai-engineer > ai-engineer
- #13 SEO / AEO Specialist (AI Search, FinTech): rag-ai-data-engineer > ai-engineer > ml-engineer > ai-platform-inference > agentic-ai-engineer
- #5 Full Stack Software Developer (React/TypeScript + Python/Node.js): ai-engineer > ml-engineer > ai-platform-inference > rag-ai-data-engineer > agentic-ai-engineer

## Decision rule

Do not select a production model from this provisional run alone. First validate the gold labels with a human reviewer, then prefer the model with the best MRR and Recall@3 subject to acceptable latency and memory. Re-run the benchmark after label validation and before implementing the Matching Engine.
