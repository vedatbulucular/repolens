# RepoLens portfolio summary

## Türkçe

**Tek cümle:** RepoLens, public GitHub repository'lerini güvenli ve deterministik kurallarla
inceleyerek geliştirici onboarding'i için açıklanabilir yapı, kalite ve sağlık sinyalleri sunan
açık kaynaklı bir platformdur.

**Kısa paragraf:** RepoLens; FastAPI, Celery, PostgreSQL, Redis ve Next.js üzerinde çalışan,
güvenilmeyen repository içeriğini hiçbir zaman yürütmeden geçici ve sınırlandırılmış bir worker
ortamında analiz eden bir modular monolith'tir. Dosya envanteri, dil ve teknoloji sinyalleri,
Python/TypeScript/JavaScript yapısı, kalite bulguları ve altı kategorili health score üretir;
sonuçları erişilebilir bir dashboard'da güvenli biçimde sunar.

**CV için üç madde:**

- Public GitHub repository edinimi için non-root, read-only, capability-free ve kaynak limitli
  Celery worker pipeline'ı geliştirdim.
- Deterministik inventory, source parsing, kalite bulguları ve açıklanabilir altı kategorili
  scoring sözleşmesini schema v1–v4 geriye uyumluluğuyla tasarladım.
- Next.js dashboard, typed API client, polling/error recovery, Vitest/Playwright testleri ve
  production Docker/CI kalite kapılarını uçtan uca uyguladım.

**LinkedIn/GitHub:** RepoLens 0.1.0 MVP'si; public GitHub repository'lerini kod çalıştırmadan,
sınırlandırılmış bir worker içinde deterministik olarak analiz ediyor. Açıklanabilir bulgular,
health score, kaynak kod yapısı ve onboarding sinyalleri FastAPI/Celery backend ile erişilebilir
Next.js dashboard üzerinde birleşiyor.

## English

**One sentence:** RepoLens is an open-source platform that safely applies deterministic analysis to
public GitHub repositories and presents explainable structure, quality, and health signals for
developer onboarding.

**Short paragraph:** RepoLens is a modular monolith built with FastAPI, Celery, PostgreSQL, Redis,
and Next.js. It treats repository content as untrusted data, analyzes it inside a temporary,
resource-bounded worker without executing repository code, and produces inventory, technology,
source-structure, quality, and six-category health signals in an accessible dashboard.

**Three CV bullets:**

- Built a non-root, read-only, capability-free, resource-bounded Celery acquisition and analysis
  pipeline for public GitHub repositories.
- Designed deterministic inventory, source parsing, quality findings, and explainable six-category
  scoring with backward-compatible result schemas v1–v4.
- Delivered a typed Next.js dashboard, polling and error recovery, Vitest/Playwright coverage, and
  production Docker and CI quality gates.

**LinkedIn/GitHub:** RepoLens 0.1.0 analyzes public GitHub repositories deterministically without
running their code. A hardened FastAPI/Celery pipeline produces evidence-backed onboarding,
structure, quality, and health signals for an accessible Next.js dashboard.

## Technologies and notable decisions

Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis, Celery, Python AST, Tree-sitter,
Next.js, React, TypeScript, Tailwind CSS, Vitest, Playwright, Docker Compose, uv, pnpm, and GitHub
Actions. Notable decisions include canonical GitHub URLs, no repository-code execution, bounded
temporary workspaces, deterministic fixed-text findings, explainable scoring, typed versioned
results, safe frontend presentation, non-root production containers, and separate liveness,
readiness, and migration responsibilities.
