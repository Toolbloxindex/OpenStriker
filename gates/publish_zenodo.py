#!/usr/bin/env python3
"""Zero-dependency Zenodo preprint publisher with pre-publish linting and deterministic tarballs.

Runs in dry-run mode by default. Pass --execute with ZENODO_TOKEN set in the environment
to create, upload, verify, and publish a Zenodo deposit (or a new version of an existing
record via --new-version-of <record_id>).

Enforces before touching the Zenodo API:
1. gates/manuscript_lint.py passes with 0 errors on paper.tex.
2. Zero Unicode em dashes (U+2014) in title, abstract, note, paper.tex, and rendered paper.pdf.
3. Deterministic reproducible source tarball (mtime=0, uid=0, gid=0, sorted archive order)
   containing the manuscript, verifiers, certificates, statement card, and SHA256SUMS.
4. MD5 of every uploaded file compared with Zenodo's reported checksum before publishing.
5. Local MD5 and SHA-256 digests recorded in ZENODO-RECEIPT.json.

The dry run lists every file that would be uploaded. Check that list: a Zenodo record
cannot be deleted once published.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
from html import escape
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
LINTER = ROOT / "manuscript_lint.py"


def file_digest_hex(path: Path, alg: str = "sha256") -> str:
    h = hashlib.new(alg)
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


SOURCE_PATTERNS = (
    "paper.tex",
    "references.bib",
    "README.md",
    "STATEMENT_CHECK.md",
    "verify*.py",
    "run_mutations.py",
    "certificate*",
    "verify/**/*",
)


def collect_sources(paper_dir: Path, extra_patterns: list[str] | None = None) -> list[tuple[str, Path]]:
    """Return sorted (archive name, path) pairs for the public source tarball."""
    found: dict[str, Path] = {}
    for pattern in (*SOURCE_PATTERNS, *(extra_patterns or [])):
        for path in paper_dir.glob(pattern):
            rel = path.relative_to(paper_dir)
            if path.is_file() and not path.is_symlink() and not {"__pycache__", ".lake", ".git"} & set(rel.parts):
                found[rel.as_posix()] = path
    return sorted(found.items())


def verify_upload(response: dict, path: Path) -> None:
    """Raise unless Zenodo's checksum for an uploaded file matches the local MD5."""
    expected = f"md5:{file_digest_hex(path, 'md5')}"
    if response.get("checksum") != expected:
        raise RuntimeError(
            f"Checksum mismatch for {path.name}: local {expected}, Zenodo {response.get('checksum')!r}. "
            "The draft was not published."
        )


def build_reproducible_tarball(paths: list[tuple[str, Path]], out_path: Path) -> None:
    with out_path.open("wb") as stream, gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tar:
            for arcname, path in sorted(paths):
                info = tar.gettarinfo(str(path), arcname=arcname)
                info.mtime = 0
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                info.mode = 0o644
                with path.open("rb") as fh:
                    tar.addfile(info, fh)


def zenodo_request(
    base_url: str,
    token: str,
    method: str,
    path: str,
    *,
    payload: dict | None = None,
    raw_file: Path | None = None,
    timeout: int = 120,
) -> dict:
    url = path if path.startswith("http") else f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    headers = {"Authorization": f"Bearer {token}"}
    data: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    elif raw_file is not None:
        headers["Content-Type"] = "application/octet-stream"
        data = raw_file.read_bytes()

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Zenodo HTTP {exc.code} on {method} {url}: {detail[:400]}") from exc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", required=True, help="Short kebab-case paper slug")
    ap.add_argument("--paper-dir", required=True, type=Path, help="Directory containing paper.tex and paper.pdf")
    ap.add_argument("--title", required=True, help="Full manuscript title")
    ap.add_argument("--author", required=True, help="Creator name in 'Family, Given' format")
    ap.add_argument("--orcid", default="", help="Optional author ORCID (0000-0000-0000-0000)")
    ap.add_argument("--affiliation", default="", help="Optional author affiliation")
    ap.add_argument("--abstract-file", required=True, type=Path, help="Plain-text abstract file")
    ap.add_argument("--keywords", required=True, help="Comma-separated keywords")
    ap.add_argument("--note", required=True, help="Short verification/edition summary")
    ap.add_argument("--repo-url", default="", help="Public repository URL for code/verification files")
    ap.add_argument("--related-url", action="append", default=[], help="Reference URL(s) (arXiv/DOI)")
    ap.add_argument("--version", default="1.0", help="Version label (default: 1.0)")
    ap.add_argument("--new-version-of", default="", help="Existing Zenodo record ID to create a new version of")
    ap.add_argument("--sandbox", action="store_true", help="Target https://sandbox.zenodo.org instead of production")
    ap.add_argument("--no-house-style", action="store_true", help="Pass --no-house-style to manuscript_lint.py")
    ap.add_argument("--allow-model-names", action="store_true", help="Pass --allow-model-names to manuscript_lint.py")
    ap.add_argument("--include", action="append", default=[], metavar="GLOB", help="Extra file glob (relative to --paper-dir) for the source tarball (repeatable)")
    ap.add_argument("--execute", action="store_true", help="Actually publish to Zenodo (requires ZENODO_TOKEN)")
    args = ap.parse_args(argv)

    paper_dir = args.paper_dir.resolve()
    tex_path = paper_dir / "paper.tex"
    pdf_path = paper_dir / "paper.pdf"
    if not tex_path.is_file() or not pdf_path.is_file():
        raise SystemExit(f"Missing paper.tex or paper.pdf in {paper_dir}")

    lint_cmd = [sys.executable, str(LINTER), str(tex_path)]
    if args.no_house_style:
        lint_cmd.append("--no-house-style")
    if args.allow_model_names:
        lint_cmd.append("--allow-model-names")
    lint = subprocess.run(lint_cmd, capture_output=True, text=True)
    if lint.returncode != 0:
        raise SystemExit(f"manuscript_lint failed:\n{lint.stdout}\n{lint.stderr}")

    abstract = args.abstract_file.read_text(encoding="utf-8").strip()
    for label, text in (("title", args.title), ("abstract", abstract), ("note", args.note)):
        if "\u2014" in text:
            raise SystemExit(f"Unicode em dash forbidden in {label}")
    if shutil.which("pdftotext"):
        pdf_text = subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True)
        if "\u2014" in pdf_text:
            raise SystemExit("Unicode em dash detected in rendered paper.pdf")

    creator: dict[str, str] = {"name": args.author.strip()}
    if args.affiliation.strip():
        creator["affiliation"] = args.affiliation.strip()
    if args.orcid.strip():
        creator["orcid"] = args.orcid.strip()

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    related = [{"identifier": u.strip(), "relation": "references", "scheme": "url"} for u in args.related_url if u.strip()]
    if args.repo_url.strip():
        related.append({"identifier": args.repo_url.strip(), "relation": "isSupplementedBy", "scheme": "url"})

    desc_parts = [f"<p>{escape(abstract)}</p>", f"<p><strong>Edition {escape(args.version)}:</strong> {escape(args.note)}</p>"]
    if args.repo_url.strip():
        u = escape(args.repo_url.strip())
        desc_parts.append(f'<p>Public code and verification files: <a href="{u}">{u}</a>.</p>')

    metadata = {
        "title": args.title.strip(),
        "upload_type": "publication",
        "publication_type": "preprint",
        "publication_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "creators": [creator],
        "description": "".join(desc_parts),
        "access_right": "open",
        "license": "cc-by-4.0",
        "version": args.version,
        "keywords": keywords,
        "related_identifiers": related,
    }

    sources = collect_sources(paper_dir, args.include)
    pdf_name = f"{args.slug}.pdf"
    tar_name = f"{args.slug}-sources.tar.gz"
    preview = {
        "mode": "EXECUTE" if args.execute else "DRY_RUN",
        "target": "sandbox.zenodo.org" if args.sandbox else "zenodo.org",
        "slug": args.slug,
        "version": args.version,
        "pdf_name": pdf_name,
        "pdf_md5": file_digest_hex(pdf_path, "md5"),
        "pdf_sha256": file_digest_hex(pdf_path, "sha256"),
        "pdf_size": pdf_path.stat().st_size,
        "source_tarball": tar_name,
        "source_files": [name for name, _path in sources],
        "metadata": metadata,
    }
    print(json.dumps(preview, indent=2, ensure_ascii=False))
    if not args.execute:
        return 0

    token = os.environ.get("ZENODO_TOKEN", "").strip()
    if not token:
        raise SystemExit("ZENODO_TOKEN environment variable is required with --execute")
    base_url = "https://sandbox.zenodo.org/api" if args.sandbox else "https://zenodo.org/api"

    with tempfile.TemporaryDirectory(prefix=f"zen-{args.slug}-") as tmpdir:
        tmp = Path(tmpdir)
        sums_path = tmp / "SHA256SUMS"
        sums_path.write_text("".join(f"{file_digest_hex(p)}  {name}\n" for name, p in sources), encoding="utf-8")
        sources = [(name, p) for name, p in sources if name != "SHA256SUMS"] + [("SHA256SUMS", sums_path)]

        tar_path = tmp / tar_name
        build_reproducible_tarball(sources, tar_path)
        meta_path = tmp / "metadata.json"
        meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        if args.new_version_of:
            nv = zenodo_request(base_url, token, "POST", f"/deposit/depositions/{args.new_version_of}/actions/newversion")
            draft_url = nv["links"]["latest_draft"]
            dep = zenodo_request(base_url, token, "GET", draft_url)
            draft_id = str(dep["id"])
            for old_f in dep.get("files", []):
                zenodo_request(base_url, token, "DELETE", f"/deposit/depositions/{draft_id}/files/{old_f['id']}")
            dep = zenodo_request(base_url, token, "PUT", f"/deposit/depositions/{draft_id}", payload={"metadata": metadata})
        else:
            dep = zenodo_request(base_url, token, "POST", "/deposit/depositions", payload={"metadata": metadata})
            draft_id = str(dep["id"])

        bucket = dep["links"]["bucket"]
        for fname, fpath in ((pdf_name, pdf_path), (tar_name, tar_path), ("metadata.json", meta_path)):
            verify_upload(zenodo_request(base_url, token, "PUT", f"{bucket}/{fname}", raw_file=fpath), fpath)

        pub = zenodo_request(base_url, token, "POST", f"/deposit/depositions/{draft_id}/actions/publish")
        receipt = {
            "slug": args.slug,
            "record_id": str(pub["id"]),
            "doi": pub.get("doi"),
            "concept_doi": pub.get("conceptdoi"),
            "version": args.version,
            "pdf_name": pdf_name,
            "pdf_md5": file_digest_hex(pdf_path, "md5"),
            "pdf_sha256": file_digest_hex(pdf_path, "sha256"),
            "published_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        (paper_dir / "ZENODO-RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        print("PUBLISHED:", json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
