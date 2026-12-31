#!/usr/bin/env python3
"""
sync_profile.py — Autonomous profile README synchronization script
Synchronizes ACESVAGE GitHub profile README with latest status across:
- python-security-toolkit (30 scripts roadmap)
- c-threat-hunter (20 programs roadmap)
- linux-admin-scripts (30 scripts roadmap)

Works both locally (inspecting filesystem / git) and in GitHub Actions (via GitHub API).
"""

import html
import os
import sys
import json
import re
from pathlib import Path
import urllib.request
import urllib.error

USER = "ACESVAGE"
REPO_NAMES = ["python-security-toolkit", "c-threat-hunter", "linux-admin-scripts"]

def get_base_dir() -> Path:
    # If script is in ACESVAGE/scripts/, base repo is ACESVAGE
    return Path(__file__).resolve().parent.parent

def inspect_local_repo(repo_path: Path):
    if not repo_path.exists():
        return None
    
    data = {}
    if repo_path.name == "python-security-toolkit":
        scripts = []
        for folder in ["recon", "scanning", "hardening", "log-analysis", "crypto", "automation"]:
            p = repo_path / folder
            if p.exists():
                for f in p.glob("*.py"):
                    if not f.name.startswith("__"):
                        scripts.append(f"{folder}/{f.name}")
        data["deployed_count"] = len(scripts)
        data["total"] = 30
        data["deployed_files"] = scripts
    elif repo_path.name == "c-threat-hunter":
        programs = []
        for folder in ["static-analysis", "process-inspection", "memory-analysis", "system-integrity"]:
            p = repo_path / folder
            if p.exists():
                for f in p.glob("*.c"):
                    programs.append(f"{folder}/{f.name}")
        data["deployed_count"] = len(programs)
        data["total"] = 20
        data["deployed_files"] = programs
    elif repo_path.name == "linux-admin-scripts":
        scripts = []
        for folder in ["admin", "cybersecurity"]:
            p = repo_path / folder
            if p.exists():
                for f in p.rglob("*.sh"):
                    rel = f.relative_to(p)
                    scripts.append(f"{folder}/{rel.as_posix()}")
        data["deployed_count"] = len(scripts)
        data["total"] = 30
        data["deployed_files"] = scripts
        
    return data

def fetch_github_api(endpoint: str, token: str = None):
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    headers = {"User-Agent": "ACESVAGE-Profile-Sync"}
    if token:
        headers["Authorization"] = f"token {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.URLError as e:
        print(f"[WARN] GitHub API request failed for {endpoint}: {e}")
        return None

def inspect_remote_repo(repo_name: str, token: str = None):
    tree = fetch_github_api(f"repos/{USER}/{repo_name}/git/trees/main?recursive=1", token)
    if not tree or "tree" not in tree:
        return None
        
    paths = [item["path"] for item in tree["tree"] if item["type"] == "blob"]
    data = {}
    if repo_name == "python-security-toolkit":
        scripts = [p for p in paths if p.endswith(".py") and not Path(p).name.startswith("__") and any(p.startswith(f) for f in ["recon/", "scanning/", "hardening/", "log-analysis/", "crypto/", "automation/"])]
        data["deployed_count"] = len(scripts)
        data["total"] = 30
        data["deployed_files"] = scripts
    elif repo_name == "c-threat-hunter":
        programs = [p for p in paths if p.endswith(".c") and any(p.startswith(f) for f in ["static-analysis/", "process-inspection/", "memory-analysis/", "system-integrity/"])]
        data["deployed_count"] = len(programs)
        data["total"] = 20
        data["deployed_files"] = programs
    elif repo_name == "linux-admin-scripts":
        scripts = [p for p in paths if p.endswith(".sh") and (p.startswith("admin/") or p.startswith("cybersecurity/"))]
        data["deployed_count"] = len(scripts)
        data["total"] = 30
        data["deployed_files"] = scripts
        
    return data

def gather_status():
    base_dir = get_base_dir()
    token = os.getenv("GITHUB_TOKEN")
    results = {}
    
    # Try local parent directory first (sister repos in C:\Users\HomePC)
    parent_dir = base_dir.parent
    for name in REPO_NAMES:
        local_dir = parent_dir / name
        info = inspect_local_repo(local_dir)
        if not info:
            info = inspect_remote_repo(name, token)
        results[name] = info
        
    return results

def update_readme(readme_path: Path, status: dict) -> bool:
    content = readme_path.read_text(encoding="utf-8")
    original = content
    
    # Check python-security-toolkit
    py_info = status.get("python-security-toolkit")
    if py_info:
        count = py_info["deployed_count"]
        # Update summary line
        content = re.sub(
            r"(<summary>🛡️ <b>python-security-toolkit</b> — 30-script Python security suite).*?(</summary>)",
            r"\1 (" + f"{count}/30 deployed" + r")\2",
            content
        )
        content = re.sub(
            r"Currently \*\*(\d+) scripts deployed\*\* with the recon phase complete and network scanning [^:]+:",
            f"Currently **{count} scripts deployed** with the recon phase complete and network scanning nearly complete:",
            content
        )

    # Check c-threat-hunter
    c_info = status.get("c-threat-hunter")
    if c_info:
        count = c_info["deployed_count"]
        # Check if details block exists, replace or update
        c_details_block = f"""<details>
<summary>🎯 <b>c-threat-hunter</b> — 20-program C malware & threat hunting suite ({count}/20 deployed)</summary>
<br/>

A low-level **20-program C suite** exploring OS internals, malware detection, and binary analysis (Win32 & POSIX). Currently **{count} program deployed** with Phase 1 static analysis underway:

| Phase | Module | Programs | What It Does |
|---|---|---|---|
| `Phase 1` | `static-analysis/` | `pe_header_parser.c` (✅ deployed), `elf_header_parser.c` (⏳ next), `section_entropy.c`, `string_extractor.c`, `hash_validator.c` | DOS/NT headers, section mapping, imports/exports, entropy calculation, string carving |
| `Phase 2` | `process-inspection/` | 🔄 *Coming soon* (`proc_enumerator.c`, `hollowing_detector.c`, etc.) | Snapshot inspection, DLL enumeration, thread start auditing, process hollowing detection |
| `Phase 3` | `memory-analysis/` | 🔄 *Coming soon* (`page_perms_audit.c`, `pattern_scanner.c`, etc.) | RWX page auditing, memory scanning, memory dumps, VAD tree walking |
| `Phase 4` | `system-integrity/` | 🔄 *Coming soon* (`autorun_auditor.c`, `hook_detector.c`, etc.) | Run keys, inline API hooks (ntdll detours), driver auditing, real-time FIM |

- Built with **C11**, cross-platform (MinGW / GCC / Clang / MSVC)
- Includes standalone compilation scripts, unified Makefiles, and modular headers

</details>"""
        # Replace existing c-threat-hunter details block
        c_pattern = r"(?s)<details>\s*<summary>🎯 <b>c-threat-hunter</b>.*?</details>"
        if re.search(c_pattern, content):
            content = re.sub(c_pattern, c_details_block, content)

    # Check linux-admin-scripts
    linux_info = status.get("linux-admin-scripts")
    if linux_info:
        count = linux_info["deployed_count"]
        linux_details_block = f"""<details>
<summary>🐧 <b>linux-admin-scripts</b> — 30-script Bash sysadmin & security suite ({count}/30 deployed)</summary>
<br/>

A structured **30-script Bash suite** covering Linux administration and cybersecurity automation. Currently **{count} scripts deployed** in Phase 1 (Foundation):

| Phase | Module | Scripts | What It Does |
|---|---|---|---|
| `Phase 1` | `admin/` | `user_management.sh`, `disk_management.sh`, `network_management.sh`, `backup_restore.sh`, `system_monitor.sh`, `log_manager.sh` | Interactive user/group administration, storage diagnostics & quotas, network diagnostics, tar/rsync incremental backups, live system monitoring, and log management & rotation |
| `Phase 2` | `cybersecurity/scanning` & `recon` | 🔄 *Coming soon* (`host_discovery.sh`, `port_scanner.sh`, `subdomain_enum.sh`, etc.) | Ping sweeps, port scanning, OSINT domain reconnaissance, system hardening |
| `Phase 3` | `cybersecurity/log-analysis` | 🔄 *Coming soon* (`failed_login_detector.sh`, `intrusion_detector.sh`, etc.) | Failed login & brute-force detection, file integrity checking, network traffic monitoring |
| `Phase 4` | `cybersecurity/ctf` | 🔄 *Coming soon* (`web_recon.sh`, `hash_cracker_helper.sh`, etc.) | Web directory busting, password hash cracking assistance, CTF utilities |

- Tested across **Ubuntu, Debian, Fedora, CentOS, RHEL, and Arch**
- Robust error handling (`set -euo pipefail`), root privilege verification, and ANSI colorized outputs

</details>"""
        linux_pattern = r"(?s)<details>\s*<summary>🐧 <b>linux-admin-scripts</b>.*?</details>"
        if re.search(linux_pattern, content):
            content = re.sub(linux_pattern, linux_details_block, content)

    # Update GitHub Trophies section if still pointing directly to broken demo
    trophy_clean = """## 🏆 GitHub Trophies

<div align="center">
  <!-- 
    NOTE: The upstream demo service (github-profile-trophy.vercel.app) has been paused by Vercel (HTTP 402 Payment Required).
    To restore trophies, deploy your own instance for free from https://github.com/ryo-ma/github-profile-trophy and update the endpoint URL.
  -->
  <a href="https://github.com/ryo-ma/github-profile-trophy">
    <img src="https://img.shields.io/badge/Trophies-Self--Host%20Instance%20Ready-00bfff?style=for-the-badge&logo=github&labelColor=0d1117" alt="GitHub Trophies Status"/>
  </a>
  <br/><br/>
  <sub><i>🏆 Showcase temporarily paused while upstream Vercel deployment is offline. Check live activity and streaks below!</i></sub>
</div>"""
    trophy_pattern = r"(?s)## 🏆 GitHub Trophies\s*<div align=\"center\">\s*<img src=\"https://github-profile-trophy\.vercel\.app/.*?</div>"
    if re.search(trophy_pattern, content):
        content = re.sub(trophy_pattern, trophy_clean, content)

    # Roadmap section is maintained directly as a compact Markdown table in README.md

    if content != original:
        readme_path.write_text(content, encoding="utf-8")
        return True
    return False


PROJECTS_META = [
    {
        "repo": "python-security-toolkit",
        "lang": "Python",
        "lang_color": "#3572A5",
        "desc": "Recon, scanning & SOC automation",
        "license": "MIT",
        "default_count": 9,
        "total": 30,
    },
    {
        "repo": "linux-admin-scripts",
        "lang": "Bash",
        "lang_color": "#3fb950",
        "desc": "Linux sysadmin & security scripts",
        "license": "MIT",
        "default_count": 6,
        "total": 30,
    },
    {
        "repo": "c-threat-hunter",
        "lang": "C",
        "lang_color": "#8b949e",
        "desc": "Binary analysis & threat hunting",
        "license": "MIT",
        "default_count": 1,
        "total": 20,
    },
]


def render_projects_svg(status: dict, theme: str = "dark") -> str:
    if theme == "light":
        bg = "#ffffff"
        bg2 = "#f6f8fa"
        border = "#d0d7de"
        title_color = "#0969da"
        desc_color = "#57606a"
        muted = "#6e7781"
        text = "#24292f"
        track = "#e6ebf1"
        bar_a = "#0969da"
        bar_b = "#1a7f37"
        pct_bg = "#eef3f8"
    else:
        bg = "#0d1117"
        bg2 = "#111822"
        border = "#21262d"
        title_color = "#58a6ff"
        desc_color = "#8b949e"
        muted = "#6e7681"
        text = "#c9d1d9"
        track = "#161b22"
        bar_a = "#58a6ff"
        bar_b = "#3fb950"
        pct_bg = "#161b22"

    cards = []
    card_w = 280
    gap = 20
    track_w = 240
    for idx, meta in enumerate(PROJECTS_META):
        x = idx * (card_w + gap)
        info = status.get(meta["repo"]) or {}
        count = int(info.get("deployed_count", meta["default_count"]))
        total = int(info.get("total", meta["total"]))
        pct = max(0, min(100, round((count / total) * 100))) if total else 0
        fill_w = max(8, round(track_w * (pct / 100))) if count > 0 else 0
        grad_id = f"barGrad-{theme}-{idx}"
        bg_id = f"cardBg-{theme}-{idx}"
        cards.append(f"""  <g transform="translate({x}, 0)">
    <defs>
      <linearGradient id="{bg_id}" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="{bg}" />
        <stop offset="100%" stop-color="{bg2}" />
      </linearGradient>
      <linearGradient id="{grad_id}" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="{bar_a}" />
        <stop offset="100%" stop-color="{bar_b}" />
      </linearGradient>
    </defs>
    <rect x="0.75" y="0.75" width="{card_w - 1.5}" height="152.5" rx="12" fill="url(#{bg_id})" stroke="{border}" stroke-width="1.25" />
    <circle cx="25" cy="26" r="4" fill="{meta["lang_color"]}" />
    <text class="mono lang" x="35" y="30" fill="{muted}">{meta["lang"]}</text>
    <rect x="218" y="16" width="42" height="19" rx="5" fill="{pct_bg}" stroke="{border}" stroke-width="1" />
    <text class="mono pct" x="239" y="29" text-anchor="middle" fill="{text}">{pct}%</text>
    <text class="sans title" x="20" y="60" fill="{title_color}">{html.escape(meta["repo"])}</text>
    <text class="sans desc" x="20" y="81" fill="{desc_color}">{html.escape(meta["desc"])}</text>
    <rect x="20" y="109" width="{track_w}" height="6" rx="3" fill="{track}" />
    <rect x="20" y="109" width="{fill_w}" height="6" rx="3" fill="url(#{grad_id})" />
    <text class="mono foot" x="20" y="135" fill="{text}">{count} / {total} deployed</text>
    <text class="mono foot" x="260" y="135" text-anchor="end" fill="{muted}">{meta["license"]}</text>
  </g>""")

    joined = "\n".join(cards)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 154" width="880" height="154" role="img" aria-label="Featured Security Toolkits Progress">
  <defs>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif; }}
      .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .lang {{ font-size: 10.5px; font-weight: 500; }}
      .pct {{ font-size: 10px; font-weight: 600; }}
      .title {{ font-size: 14.5px; font-weight: 700; letter-spacing: -0.2px; }}
      .desc {{ font-size: 11.5px; font-weight: 400; }}
      .foot {{ font-size: 10.5px; font-weight: 500; }}
    </style>
  </defs>
{joined}
</svg>
"""


def update_projects_svgs(base_dir: Path, status: dict) -> bool:
    assets_dir = base_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    changed = False
    for theme in ("dark", "light"):
        out_path = assets_dir / f"projects-{theme}.svg"
        svg = render_projects_svg(status, theme)
        existing = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        if svg != existing:
            out_path.write_text(svg, encoding="utf-8")
            changed = True
    return changed


def main():
    base_dir = get_base_dir()
    readme_path = base_dir / "README.md"
    if not readme_path.exists():
        print(f"[ERROR] README.md not found at {readme_path}")
        sys.exit(1)
        
    print("[INFO] Gathering companion repository status...")
    status = gather_status()
    for name, info in status.items():
        if info:
            print(f"  - {name}: {info['deployed_count']}/{info['total']} items deployed")
        else:
            print(f"  - {name}: [not found or API limit]")
            
    print("[INFO] Updating README.md...")
    readme_changed = update_readme(readme_path, status)
    svgs_changed = update_projects_svgs(base_dir, status)
    if readme_changed or svgs_changed:
        print("[SUCCESS] Profile README/SVGs synchronized and updated.")
    else:
        print("[INFO] Profile README and SVGs are already up to date.")

if __name__ == "__main__":
    main()
