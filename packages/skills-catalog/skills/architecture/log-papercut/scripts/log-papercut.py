#!/usr/bin/env python3
"""Helper CLI for logging, deduplicating, resolving, and summarizing papercuts."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

PRIMARY_REL_PATH = Path(".memory-bank/papercuts.md")
LEGACY_REL_PATH = Path(".memory-bank/pappercut.md")

INITIAL_TEMPLATE = (
    "# Papercuts\n\n"
    "Atritos recorrentes do repositório e dos plugins. Formato: ver skill `log-papercut`.\n\n"
    "## Open\n\n"
    "## Resolved\n"
)

GIT_HASH_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
ORIGIN_RE = re.compile(r"^-\s+\[[ xX]\]\s+`[^`]+`\s+—\s+`[^`]+`\s+—\s+`([^`]+)`\s+—")


def resolve_log_path(repo_root: Path) -> Path:
    """Resolve the papercut file path, keeping legacy filename compatibility."""
    # Prefere o caminho canônico; cai para o legado se apenas ele existir
    primary = repo_root / PRIMARY_REL_PATH
    if primary.exists():
        return primary
    legacy = repo_root / LEGACY_REL_PATH
    if legacy.exists():
        return legacy
    return primary


def ensure_log_file(log_path: Path) -> list[str]:
    """Create the log file from template if missing and return its lines."""
    if not log_path.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(INITIAL_TEMPLATE, encoding="utf-8")

    lines = log_path.read_text(encoding="utf-8").splitlines()
    # Garante que as seções obrigatórias existam mesmo em arquivos editados manualmente
    if "## Open" not in lines:
        if lines and lines[-1] != "":
            lines.append("")
        lines.append("## Open")
    if "## Resolved" not in lines:
        if lines and lines[-1] != "":
            lines.append("")
        lines.append("## Resolved")
    return lines


def find_section_bounds(lines: list[str]) -> tuple[int, int]:
    """Return (open_header_idx, resolved_header_idx)."""
    open_idx = lines.index("## Open")
    resolved_idx = lines.index("## Resolved")
    return open_idx, resolved_idx


def sanitize_single_line(text: str) -> str:
    """Collapse newlines/tabs into single spaces and trim trailing period."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned.rstrip(".")


def write_lines(log_path: Path, lines: list[str]) -> None:
    """Write lines back to disk ensuring a trailing newline."""
    content = "\n".join(lines).rstrip("\n") + "\n"
    log_path.write_text(content, encoding="utf-8")


def cmd_search(args: argparse.Namespace) -> int:
    """Search entries case-insensitively without printing the whole file."""
    log_path = resolve_log_path(Path(args.repo).resolve())
    if not log_path.exists():
        print(f"Nenhum arquivo de papercuts encontrado em {log_path}.")
        return 0

    keyword = args.keyword.lower()
    section = "Header"
    matches: list[str] = []

    for idx, line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if stripped == "## Open":
            section = "Open"
            continue
        if stripped == "## Resolved":
            section = "Resolved"
            continue
        if keyword in line.lower():
            matches.append(f"L{idx} [{section}] {line}")

    if not matches:
        print(f"Nenhuma entrada encontrada para '{args.keyword}' em {log_path}.")
        return 0

    for match in matches:
        print(match)
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    """Append a formatted papercut entry at the end of the Open section."""
    log_path = resolve_log_path(Path(args.repo).resolve())
    lines = ensure_log_file(log_path)
    open_idx, resolved_idx = find_section_bounds(lines)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent = sanitize_single_line(args.agent).lower()
    origin = sanitize_single_line(args.origin)
    friction = sanitize_single_line(args.friction)
    fix = sanitize_single_line(args.fix)

    if args.regression:
        friction = f"{friction} (regressão)"

    entry = f"- [ ] `{timestamp}` — `{agent}` — `{origin}` — {friction}. Correção: {fix}."

    # Insere no fim da seção Open para reduzir conflitos de merge entre branches
    if open_idx < resolved_idx:
        insert_idx = resolved_idx
        while insert_idx > open_idx + 1 and lines[insert_idx - 1].strip() == "":
            insert_idx -= 1
        lines.insert(insert_idx, entry)
        # Mantém uma linha em branco separando ## Open de ## Resolved
        if insert_idx + 1 < len(lines) and lines[insert_idx + 1].strip() == "## Resolved":
            lines.insert(insert_idx + 1, "")
    else:
        lines.append(entry)

    write_lines(log_path, lines)
    print(f"Arquivo: {log_path}")
    print(entry)
    return 0


def validate_open_line(lines: list[str], line_num: int) -> tuple[int, str]:
    """Validate that a 1-based line number points to an open papercut item."""
    if line_num < 1 or line_num > len(lines):
        raise ValueError(f"Linha {line_num} fora do intervalo (1..{len(lines)}).")

    idx = line_num - 1
    open_idx, resolved_idx = find_section_bounds(lines)

    # Verifica se está dentro da seção ## Open (mesmo se ## Resolved vier antes por edição manual)
    in_open = (
        open_idx < idx < resolved_idx
        if open_idx < resolved_idx
        else idx > open_idx
    )
    if not in_open:
        raise ValueError(f"A linha {line_num} não está na seção ## Open.")

    line = lines[idx]
    if not line.startswith("- [ ] "):
        raise ValueError(f"A linha {line_num} não é uma entrada aberta ('- [ ] ').")
    return idx, line


def cmd_seen(args: argparse.Namespace) -> int:
    """Append a compact +visto marker to an existing open entry."""
    log_path = resolve_log_path(Path(args.repo).resolve())
    if not log_path.exists():
        print(f"Erro: arquivo não encontrado em {log_path}.", file=sys.stderr)
        return 1

    lines = log_path.read_text(encoding="utf-8").splitlines()
    try:
        idx, line = validate_open_line(lines, args.line)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    short_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    agent = sanitize_single_line(args.agent).lower()
    updated = f"{line.rstrip()} +visto `{short_date}` `{agent}`"
    lines[idx] = updated

    write_lines(log_path, lines)
    print(updated)
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    """Mark an open entry as resolved and move it to the end of Resolved."""
    log_path = resolve_log_path(Path(args.repo).resolve())
    if not log_path.exists():
        print(f"Erro: arquivo não encontrado em {log_path}.", file=sys.stderr)
        return 1

    lines = log_path.read_text(encoding="utf-8").splitlines()
    try:
        idx, line = validate_open_line(lines, args.line)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    short_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    note = sanitize_single_line(args.note)
    formatted_note = f"`{note}`" if GIT_HASH_RE.match(note) else note
    resolved_entry = "- [x] " + line[len("- [ ] "):].rstrip() + f" — resolvido {short_date} {formatted_note}"

    # Remove da seção Open e anexa ao final de Resolved
    lines.pop(idx)
    lines.append(resolved_entry)

    write_lines(log_path, lines)
    print(resolved_entry)
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Print summary counts and rank open papercuts by +visto occurrences."""
    log_path = resolve_log_path(Path(args.repo).resolve())
    if not log_path.exists():
        print(f"Open: 0 | Resolved: 0 (arquivo ainda não existe em {log_path})")
        return 0

    lines = log_path.read_text(encoding="utf-8").splitlines()
    section = "Header"
    open_items: list[tuple[int, int, str, str]] = []
    resolved_count = 0
    origin_counts: dict[str, int] = {}

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped == "## Open":
            section = "Open"
            continue
        if stripped == "## Resolved":
            section = "Resolved"
            continue

        if section == "Open" and line.startswith("- [ ] "):
            seen_count = line.count("+visto")
            origin_match = ORIGIN_RE.search(line)
            origin = origin_match.group(1) if origin_match else "desconhecida"
            origin_counts[origin] = origin_counts.get(origin, 0) + 1
            open_items.append((seen_count, idx, origin, line))
        elif section == "Resolved" and line.startswith("- [x] "):
            resolved_count += 1

    print(f"Arquivo: {log_path}")
    print(f"Open: {len(open_items)} | Resolved: {resolved_count}")

    if origin_counts:
        print("Abertos por origem:")
        for origin, count in sorted(origin_counts.items(), key=lambda item: (-item[1], item[0])):
            print(f"  - {origin}: {count}")

    if open_items:
        print("Ranking de abertos (por +visto):")
        for seen_count, line_num, _, line in sorted(open_items, key=lambda item: (-item[0], item[1])):
            print(f"  L{line_num} (+visto={seen_count}): {line}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(description="Gerencia registros de papercuts.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # search
    p_search = subparsers.add_parser("search", help="Busca entradas por palavra-chave.")
    p_search.add_argument("keyword", help="Termo técnico âncora para busca.")
    p_search.add_argument("--repo", default=".", help="Raiz do repositório (padrão: .).")
    p_search.set_defaults(func=cmd_search)

    # add
    p_add = subparsers.add_parser("add", help="Adiciona uma nova entrada em ## Open.")
    p_add.add_argument("--agent", required=True, help="Identificador curto do agente.")
    p_add.add_argument("--origin", required=True, help="Origem: repo, plugin:<nome>@<versão>, skill:<nome>.")
    p_add.add_argument("--friction", required=True, help="Descrição do atrito em uma frase.")
    p_add.add_argument("--fix", required=True, help="Menor correção útil em uma frase.")
    p_add.add_argument("--regression", action="store_true", help="Marca como regressão de item já resolvido.")
    p_add.add_argument("--repo", default=".", help="Raiz do repositório (padrão: .).")
    p_add.set_defaults(func=cmd_add)

    # seen
    p_seen = subparsers.add_parser("seen", help="Adiciona +visto a uma entrada aberta.")
    p_seen.add_argument("--line", type=int, required=True, help="Número da linha (1-indexed).")
    p_seen.add_argument("--agent", required=True, help="Identificador curto do agente.")
    p_seen.add_argument("--repo", default=".", help="Raiz do repositório (padrão: .).")
    p_seen.set_defaults(func=cmd_seen)

    # resolve
    p_resolve = subparsers.add_parser("resolve", help="Move uma entrada aberta para ## Resolved.")
    p_resolve.add_argument("--line", type=int, required=True, help="Número da linha (1-indexed).")
    p_resolve.add_argument("--note", required=True, help="Hash do commit ou nota (ex.: obsoleto, encaminhado #123).")
    p_resolve.add_argument("--repo", default=".", help="Raiz do repositório (padrão: .).")
    p_resolve.set_defaults(func=cmd_resolve)

    # stats
    p_stats = subparsers.add_parser("stats", help="Mostra contagem e ranking de abertos.")
    p_stats.add_argument("--repo", default=".", help="Raiz do repositório (padrão: .).")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
