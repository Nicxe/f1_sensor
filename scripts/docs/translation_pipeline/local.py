"""Interaktiv guide för nya dokumentspråk och lokal förhandsvisning."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile

from . import catalogs, keychain, manifest, translate
from .checkpoint import checkpoint, keys_for, preview
from .engine import execute, structural_errors, write_json
from .extract import ROOT
from .locale import locale_catalog, new_glossary
from .provider import DEFAULT_MODEL, ProviderError
from .write import write_result

BATCH_SIZE = 40
COMMAND = "npm run docs:translations:local"


def catalog(root):
    return json.loads(locale_catalog(root).read_text(encoding="utf-8"))


def languages(root):
    """Offer the language codes supported by this site's local search index."""
    codes = sorted(
        p.name.split(".")[1]
        for p in (root / "node_modules/lunr-languages").glob("lunr.??.js")
        # du and jp are aliases. The Thai tokenizer fails in our multilingual index.
        if p.name not in {"lunr.du.js", "lunr.jp.js", "lunr.th.js"}
    )
    if not codes:
        raise ValueError("Sökindexets språk saknas. Kör npm ci i projektmappen.")
    names = subprocess.run(
        [
            "node",
            "-e",
            """
        const names = new Intl.DisplayNames(['en'], {type: 'language'});
        const labels = new Intl.DisplayNames(['sv'], {type: 'language'});
        console.log(JSON.stringify(process.argv.slice(1).map(code =>
          [code, [names.of(code), labels.of(code), new Intl.DisplayNames([code], {type:"language"}).of(code)]])));
        """,
            *codes,
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    return dict(json.loads(names.stdout))


def check_new(root, code):
    if code.casefold() in {key.casefold() for key in catalog(root)}:
        raise ValueError(f"{code} finns redan. Välj 2 för att förhandsvisa språket.")
    for path in (root / "i18n" / code, manifest.manifest_path(root, code)):
        if path.exists() or path.is_symlink():
            raise ValueError(
                f"Befintligt utkast i {path}. Kontrollera filerna innan du fortsätter."
            )


def glossary_for(root, code, name):
    path = root / "i18n/glossary" / f"{code}.json"
    if not path.exists():
        return new_glossary(root, code, name)
    glossary = translate.load_glossary(root, code)
    if glossary.get("locale") != code or not glossary.get("language"):
        raise ValueError(f"Kontrollera språk och språkkod i {path}.")
    return glossary


def show_progress(state):
    saved, total = state["saved"], state["total"]
    usage = state["usage"]
    status = {
        "interrupted": "Avbruten",
        "complete": "Översättningen klar",
        "retrying": "Nytt försök",
    }.get(state["status"], "Översätter")
    unknown = " + okänd kostnad" if usage["estimated_usd"] is None else ""
    print(
        f"{status}  {saved}/{total} ({saved / total:.1%})  ·  "
        f"{usage['batches']} anrop  ·  {usage['known_usd']:.4f} USD{unknown}",
        flush=True,
    )


def confirm(question):
    return input(f"{question} [j/N] ").strip().lower() in {"j", "ja"}


def verify_plan(root, result, glossary):
    # The writer rechecks selected documents. Also catch entirely new pages.
    code = result["locale"]
    if (
        glossary_for(root, code, glossary["language"]) != glossary
        or translate.prepare(root, code)["inputs"] != result["inputs"]
        or any(manifest.digest(root / k) != v for k, v in result["config"].items())
    ):
        raise ValueError(
            "Underlaget har ändrats. Kör guiden igen för en ny uppskattning."
        )


def install(root, result, glossary, native_name):
    """Render in isolation. Register the locale last so failures cannot activate it."""
    code = result["locale"]
    private = root / ".translation-cache"
    with tempfile.TemporaryDirectory(dir=private) as directory:
        stage = Path(directory)
        for name in ("docs", "blog", "src", *catalogs.CONFIG):
            if (root / name).exists():
                (stage / name).symlink_to(root / name)
        report = write_result(
            stage, code, catalogs.documents(result), machine_check=True
        )
        catalogs.write(stage, result)
        if not report["written"]:
            raise ValueError("Inga filer kunde skapas.")
        # Different locales can translate concurrently but share locales.json.
        with (private / "registration.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            check_new(root, code)
            verify_plan(root, result, glossary)
            registry = catalog(root)
            registry[code] = {"label": native_name}
            files = [Path("i18n") / code, manifest.manifest_path(Path(), code)]
            terms = Path("i18n/glossary") / f"{code}.json"
            if not (root / terms).exists():
                write_json(stage / terms, glossary)
                files.append(terms)
            moved = []
            try:
                for path in files:
                    (root / path).parent.mkdir(parents=True, exist_ok=True)
                    (stage / path).rename(root / path)
                    moved.append(path)
                write_json(locale_catalog(root), registry)
            except BaseException:
                if code not in catalog(root):
                    for path in reversed(moved):
                        (root / path).rename(stage / path)
                raise


def create(root, code, *, plan_only=False, prompt_key=False):
    available = languages(root)
    if code in catalog(root):
        raise ValueError(f"{code} finns redan. Välj 2 för att förhandsvisa språket.")
    if code not in available:
        raise ValueError("Välj en språkkod som stöds av webbplatsens sökindex.")
    check_new(root, code)
    name, label, native_name = available[code]
    glossary = glossary_for(root, code, name)
    language = glossary["language"]
    result = translate.prepare(root, code)
    catalogs.prepare(root, result)
    units = result["units"]
    if not units:
        raise ValueError("Inga engelska källtexter hittades.")
    if result["review_required"]:
        raise ValueError(
            f"Saknar översättningsbar text. Granska {', '.join(result['review_required'])}."
        )
    if any(u.get("message_id") == "unknown" for u in units):
        raise ValueError(
            "En gränssnittstext saknar stabilt ID. Kontrollera källtexten."
        )
    keys = keys_for(units, code, glossary, DEFAULT_MODEL, language)
    if len(keys) != len(units):
        raise ValueError("Flera texter har samma ID.")
    path = root / ".translation-cache" / f"{code}.sqlite3"
    saved = preview(path, units, keys)
    for key in structural_errors(root, units, saved):
        del saved[key]
    translate.update_estimate(result, saved, glossary, language, BATCH_SIZE)
    summary, cost = result["summary"], result["cost"]
    print(
        f"\n{label.capitalize()} ({code})  ·  {DEFAULT_MODEL}\n"
        f"{len(result['files'])} källfiler  ·  {len(result['catalogs'])} språkkataloger  ·  {len(units)} segment\n"
        f"{len(saved)} sparade  ·  {summary['remaining_units']} kvar\n"
        f"Beräknade token för återstående arbete  "
        f"{cost['estimated_input_tokens']} in / {cost['estimated_output_tokens']} ut\n"
        f"Uppskattad kostnad  {cost['estimated_usd']:.4f} USD "
        "(ingen budgetgräns, extra AI-granskning och nya försök tillkommer)."
    )
    if plan_only:
        return False
    question = (
        "Skicka återstående texter till OpenAI och skapa språkets utkast lokalt?"
        if summary["remaining_units"]
        else "Skapa lokalt utkast från sparade texter utan API-anrop?"
    )
    if not confirm(question):
        print("Avbrutet. Inga anrop eller ändringar.")
        return False
    with checkpoint(path, units, keys) as cache:
        check_new(root, code)
        verify_plan(root, result, glossary)
        if cache.targets != saved:
            broken = structural_errors(root, units, cache.targets)
            cache.invalidate(broken)
            cache.reused = len(cache.targets)
        if not saved.keys() <= cache.targets.keys():
            raise ValueError("Sparade texter har ändrats. Kör guiden igen.")
        provider = None
        if len(cache.targets) < len(units):
            get_provider = (
                keychain.prompt_provider if prompt_key else keychain.local_provider
            )
            provider = get_provider(DEFAULT_MODEL)
        execute(
            root,
            result,
            cache,
            provider,
            glossary,
            language,
            BATCH_SIZE,
            on_progress=show_progress,
        )
        install(root, result, glossary, native_name)
    total = result["cumulative_usage"]
    note = " + okänd kostnad" if total["estimated_usd"] is None else ""
    print(
        f"Totalt för samma plan  {total['input_tokens']} token in / {total['output_tokens']} ut  ·  "
        f"{total['known_usd']:.4f} USD{note}"
    )
    print(
        f"\nSpråket finns i i18n/{code}/. Maskinkontrollen är klar. Kör webbplatsens tester före publicering.\n"
        f"Förhandsvisa igen med {COMMAND} -- --preview {code}"
    )
    return True


def serve(root, code):
    if code not in catalog(root):
        raise ValueError("Välj ett språk som redan finns på webbplatsen.")
    host = "127.0.0.1"
    with socket.socket() as sock:
        sock.bind((host, 0))
        port = sock.getsockname()[1]
    url = f"http://{host}:{port}/f1_sensor/" + ("" if code == "en" else f"{code}/")
    print(
        f"\nFörhandsvisning när servern är klar  {url}\nStoppa med Ctrl+C.", flush=True
    )
    env = {
        k: v for k, v in os.environ.items() if k not in {"OPENAI_KEY", "OPENAI_API_KEY"}
    }
    env["F1_DOCS_BASE_URL"] = "/f1_sensor/"
    subprocess.run(
        [
            str(root / "node_modules/.bin/docusaurus"),
            "start",
            "--locale",
            code,
            "--host",
            host,
            "--port",
            str(port),
            "--no-open",
        ],
        cwd=root,
        env=env,
        check=True,
    )


def guide(root):
    print(
        "\nF1 Sensor  ·  Dokumentation\n"
        "  1  Lägg till ett språk eller fortsätt efter avbrott\n"
        "  2  Förhandsvisa ett befintligt språk\n"
        "  3  Spara eller byt OpenAI-nyckel i macOS Nyckelhanterare\n"
        "  4  Lägg till eller fortsätt med en tillfällig API-nyckel utan Nyckelhanterare\n"
        "  0  Avsluta"
    )
    choice = input("Välj 0–4  ").strip()
    if choice in ("", "0"):
        return
    if choice == "3":
        keychain.save_key()
        return
    if choice == "2":
        print("Tillgängliga språk  " + ", ".join(catalog(root)))
        serve(root, input("Språkkod  ").strip())
        return
    if choice not in {"1", "4"}:
        raise ValueError("Välj 0, 1, 2, 3 eller 4.")
    existing = catalog(root)
    for code, (_, label, _) in languages(root).items():
        if code not in existing:
            resume = (
                "  ·  sparad körning"
                if (root / ".translation-cache" / f"{code}.sqlite3").exists()
                else ""
            )
            print(f"  {code}  {label.capitalize()}{resume}")
    code = input("Språkkod, till exempel nl för nederländska  ").strip().lower()
    if create(root, code, prompt_key=choice == "4") and confirm(
        "Starta lokal förhandsvisning nu?"
    ):
        serve(root, code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--plan", metavar="KOD", help="Visa återstående arbete utan API-anrop"
    )
    mode.add_argument("--preview", metavar="KOD", help="Starta lokal förhandsvisning")
    args = parser.parse_args()
    try:
        if args.plan:
            create(ROOT, args.plan, plan_only=True)
        elif args.preview:
            serve(ROOT, args.preview)
        else:
            guide(ROOT)
    except (KeyboardInterrupt, EOFError):
        print(
            "\nAvslutat. Välj samma språk igen för att fortsätta ett avbrutet arbete."
        )
        return 130
    except (
        ValueError,
        ProviderError,
        OSError,
        sqlite3.Error,
        subprocess.CalledProcessError,
    ) as error:
        message = str(error)
        if isinstance(error, ProviderError) and "HTTP 401" in message:
            message = "OpenAI avvisade nyckeln (HTTP 401). Kontrollera API-nyckeln och välj 4 för att ange den på nytt."
        print(
            f"\n{message}\nSparade översättningar finns kvar. Kör {COMMAND} igen.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
