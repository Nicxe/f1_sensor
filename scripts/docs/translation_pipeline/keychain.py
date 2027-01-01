"""Read local credentials without passing secrets in command arguments."""

import getpass
import os
import subprocess
import sys
import warnings

from .provider import OpenAIProvider, resolve_api_key

ITEM = ["-s", "F1 Sensor Docs", "-a", "OpenAI"]
SECURITY = "/usr/bin/security"


def save_key():
    if sys.platform != "darwin" or not sys.stdin.isatty():
        raise ValueError("Öppna guiden i Terminal på din Mac för att spara nyckeln.")
    print("Skriv eller klistra in nyckeln i macOS dolda lösenordsfråga och bekräfta.")
    # security prompts directly on the terminal when -w is the final option.
    # An empty trusted application list requires user approval on first retrieval.
    result = subprocess.run(
        [SECURITY, "add-generic-password", *ITEM, "-U", "-T", "", "-w"],
        check=False,
    )
    if result.returncode:
        raise ValueError("Nyckeln kunde inte sparas i Nyckelhanterare.")
    print("Nyckeln har sparats i Nyckelhanterare som F1 Sensor Docs.")


def prompt_provider(model: str) -> OpenAIProvider:
    """Use a single hidden entry for this run, independent of Keychain and the shell."""
    if not sys.stdin.isatty():
        raise ValueError("Öppna guiden direkt i Terminal för att ange nyckeln dolt.")
    # getpass normally falls back to visible input if it cannot disable echo.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            key = getpass.getpass("OpenAI API-nyckel (dold, sparas inte)  ").strip()
        except getpass.GetPassWarning:
            raise ValueError(
                "Dold inmatning saknas. Öppna guiden i Terminal."
            ) from None
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("Ange en giltig API-nyckel på en rad utan mellanslag.")
    return OpenAIProvider(model=model, environ={"OPENAI_KEY": key})


def local_provider(model: str) -> OpenAIProvider:
    # Called only after approval and only when some segments need translation.
    if sys.platform == "darwin":
        result = subprocess.run(
            [SECURITY, "find-generic-password", *ITEM, "-w"],
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            key = result.stdout.decode("utf-8").strip()
            if key and key.isascii() and not any(c.isspace() for c in key):
                return OpenAIProvider(model=model, environ={"OPENAI_KEY": key})
            raise ValueError("Ogiltig nyckel. Spara den igen med alternativ 3.")
        # errSecItemNotFound (-25300) as a process exit code
        if result.returncode != 44:
            raise ValueError(
                "Nyckelhanteraren nekade åtkomsten. Välj 4 för att ange nyckeln utan Nyckelhanterare."
            )
    if resolve_api_key(os.environ):
        print("Använder OpenAI-nyckeln från den här terminalens miljö.")
        return OpenAIProvider(model=model)
    raise ValueError(
        "API-nyckel saknas. Kör guiden igen och välj 4 för att ange nyckeln tillfälligt."
    )
