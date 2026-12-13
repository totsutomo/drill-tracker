import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO = Path(r"C:\Users\totsu\projects\drill-tracker")
DB_PATH = REPO / "data.db"
PORT = 8012
BASE_URL = f"http://127.0.0.1:{PORT}"
WRITE_TOKEN = "test-local-token-symmetry"


def wait_for_server(timeout_s=15):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/build-info", timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("Server failed to start")


def api_get(path):
    with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    backup_dir = Path(tempfile.mkdtemp(prefix="drill_sym_bak_"))
    backup_db = backup_dir / "data.db"
    shutil.copy2(DB_PATH, backup_db)

    env = os.environ.copy()
    env.pop("TURSO_DATABASE_URL", None)
    env.pop("TURSO_AUTH_TOKEN", None)
    env.pop("STUDY_TRACKER_SYNC_TOKEN", None)
    env["DRILL_WRITE_TOKEN"] = WRITE_TOKEN

    proc = subprocess.Popen(
        [str(REPO / ".venv" / "Scripts" / "python.exe"), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=str(REPO),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    page_errors = []

    try:
        wait_for_server()
        print("1. Server started on", BASE_URL)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.add_init_script("localStorage.setItem('drill_onboarding_seen', '1');")
            page.on("dialog", lambda d: d.accept())

            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_selector("#today-goal-list .problem-row-rate")

            # --- Entry 1: Today Pending Row -> Detail Sheet ---
            first_pending = page.locator("#today-goal-list .problem-row-rate").first
            pid = int(first_pending.get_attribute("data-problem-id"))
            first_pending.locator(".problem-info").click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden)")
            page.wait_for_selector(".detail-history-item, .detail-section")

            # Verify bottom-sheet geometry on PC (1280x800): bottom aligned & centered over main column
            sheet_box = page.locator(".detail-sheet").bounding_box()
            assert sheet_box is not None
            assert sheet_box["y"] + sheet_box["height"] >= 795, f"PC sheet should sit at bottom: {sheet_box}"
            main_center = 220 + (1280 - 220) / 2
            sheet_center = sheet_box["x"] + sheet_box["width"] / 2
            assert abs(sheet_center - main_center) < 30, f"PC sheet should center over main area: {sheet_center} vs {main_center}"
            print(f"2. Entry 1 (Today Pending) opened bottom sheet cleanly on PC (pid={pid})")

            # Close via Escape key
            page.keyboard.press("Escape")
            page.wait_for_selector("#problem-detail-overlay", state="hidden")

            # --- Entry 2: Rate problem -> Today Done Row -> Auto-expanded edit + draft memo preserved ---
            page.locator(f"#today-goal-list .problem-row-rate[data-problem-id='{pid}'] .rate-btn[data-rating='3']").click()
            page.wait_for_timeout(400)
            page.locator("#today-goal-list .today-done-row").first.locator(".problem-info").click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden) .detail-edit-box")

            # Type draft memo -> change rating to 5 -> select mistake chip -> verify draft memo NOT wiped!
            ta = page.locator(".detail-edit-box .note-edit-textarea")
            ta.fill("書きかけテストメモ")
            page.locator(".detail-edit-box .rate-btn[data-rating='5']").click()
            page.wait_for_timeout(350)
            assert page.locator(".detail-edit-box").is_visible(), "Edit box must stay open after rating change"
            assert page.locator(".detail-edit-box .note-edit-textarea").input_value() == "書きかけテストメモ", \
                "Draft memo must be preserved after rating change"

            page.locator(".detail-edit-box .mistake-chip").first.click()
            page.wait_for_timeout(350)
            assert page.locator(".detail-edit-box .note-edit-textarea").input_value() == "書きかけテストメモ", \
                "Draft memo must be preserved after mistake chip click"

            page.locator(".detail-edit-box .note-edit-save").click()
            page.wait_for_timeout(350)

            # Star inside Detail Sheet -> verify cross-tab sync
            star_btn = page.locator(".detail-action-btn").first
            if "重要 ON" not in star_btn.inner_text():
                star_btn.click()
                page.wait_for_timeout(350)
            assert "重要 ON" in page.locator(".detail-action-btn").first.inner_text()
            print("3. Entry 2 (Today Done) auto-expanded edit, preserved draft memo, saved memo & starred")

            # Use '本棚で見る' jump button inside sheet -> should close sheet and reveal problem in Bookshelf
            page.locator(".detail-action-btn.jump-btn").click()
            page.wait_for_selector("#problem-detail-overlay", state="hidden")
            page.wait_for_selector(f"#bookshelf-tree .problem-row-book[data-problem-id='{pid}']")
            bs_row = page.locator(f"#bookshelf-tree .problem-row-book[data-problem-id='{pid}']")
            assert bs_row.locator(".star-btn.active").count() == 1, "Starred state should sync to Bookshelf"
            assert "評価5" in bs_row.locator(".p-meta").inner_text(), f"Rating 5 should sync to Bookshelf: {bs_row.locator('.p-meta').inner_text()}"
            print("4. Jump to Bookshelf & cross-tab sync (rating + star) verified")

            # --- Entry 3: Bookshelf Row -> Detail Sheet ---
            bs_row.locator(".problem-info").click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden) .detail-history-item")
            page.keyboard.press("Escape")
            page.wait_for_selector("#problem-detail-overlay", state="hidden")
            print("5. Entry 3 (Bookshelf) opened unified Detail Sheet")

            # --- Entry 4: Notes Tab -> Detail Sheet ---
            page.click(".tab-btn[data-tab='tab-notes']")
            page.wait_for_selector("#notes-list .note-card-tappable")
            page.locator("#notes-list .note-card-tappable").first.click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden) .detail-edit-box")
            page.keyboard.press("Escape")
            page.wait_for_selector("#problem-detail-overlay", state="hidden")
            print("6. Entry 4 (Notes Tab) opened unified Detail Sheet directly to attempt edit")

            # --- Entry 5: Starred Drawer -> Detail Sheet (stacked above drawer!) ---
            page.click("#starred-btn")
            page.wait_for_selector("#starred-drawer.open .starred-card-body")
            page.locator("#starred-drawer .starred-card-body").first.click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden)")
            # Close detail sheet with Escape -> starred drawer should STILL be open underneath, second Escape closes drawer
            page.keyboard.press("Escape")
            page.wait_for_selector("#problem-detail-overlay", state="hidden")
            assert page.locator("#starred-drawer").evaluate("el => el.classList.contains('open')"), \
                "Starred drawer should stay open after closing detail sheet"
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
            print("7. Entry 5 (Starred Drawer) opened unified Detail Sheet cleanly above drawer")

            # --- Entry 6: Stats Weak List -> Detail Sheet ---
            page.click(".tab-btn[data-tab='tab-stats']")
            page.wait_for_selector("#stats-weak-list .weak-row", timeout=8000)
            page.locator("#stats-weak-list .weak-row").first.click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden)")
            page.keyboard.press("Escape")
            page.wait_for_selector("#problem-detail-overlay", state="hidden")
            print("8. Entry 6 (Stats Weak List) opened unified Detail Sheet")

            # --- Delete attempt from Detail Sheet -> verify Today Done updates ---
            page.click(".tab-btn[data-tab='tab-today']")
            page.wait_for_selector("#today-goal-list .today-done-row")
            done_before = page.locator("#today-goal-list .today-done-row").count()
            page.locator("#today-goal-list .today-done-row").first.locator(".problem-info").click()
            page.wait_for_selector(".detail-edit-box .detail-del-inline")
            page.locator(".detail-edit-box .detail-del-inline").click()
            page.wait_for_timeout(500)
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            done_after = page.locator("#today-goal-list .today-done-row").count()
            assert done_after == done_before - 1, f"Delete from detail sheet should remove Today Done row ({done_before} -> {done_after})"
            print("9. Delete attempt from Today Done via Detail Sheet updated Today tab immediately")

            # --- Offline Rating + Offline Edit inside Detail Sheet + Auto-sync ---
            context.set_offline(True)
            page.evaluate("window.dispatchEvent(new Event('offline'))")
            page.wait_for_timeout(150)
            off_row = page.locator("#today-goal-list .problem-row-rate").first
            off_pid = int(off_row.get_attribute("data-problem-id"))
            off_row.locator(".rate-btn[data-rating='2']").click()
            page.wait_for_timeout(200)
            page.locator("#today-goal-list .today-done-row").first.locator(".problem-info").click()
            page.wait_for_selector(".detail-edit-box")
            page.locator(".detail-edit-box .rate-btn[data-rating='4']").click()
            page.wait_for_timeout(150)
            page.locator(".detail-edit-box .note-edit-textarea").fill("オフライン詳細シート編集")
            page.locator(".detail-edit-box .note-edit-save").click()
            page.wait_for_timeout(150)
            page.keyboard.press("Escape")

            context.set_offline(False)
            page.evaluate("window.dispatchEvent(new Event('online'))")
            page.wait_for_function(
                "() => JSON.parse(localStorage.getItem('drill_pending_attempts_v1') || '[]').length === 0",
                timeout=10000,
            )
            server_off = api_get(f"/api/problems/{off_pid}")
            matched = [a for a in server_off["attempts"] if a.get("memo") == "オフライン詳細シート編集"]
            assert len(matched) == 1 and matched[0]["rating"] == 4, f"Offline detail edit sync mismatch: {matched}"
            print("10. Offline rating + Detail Sheet edit + online auto-sync verified")

            # --- Responsive Layout Checks with Detail Sheet Open (390 / 1280 / 1536) ---
            page.locator("#today-goal-list .problem-row-rate").first.locator(".problem-info").click()
            page.wait_for_selector("#problem-detail-overlay:not(.hidden)")
            for w, h in [(390, 844), (1280, 800), (1536, 900)]:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(150)
                overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow, f"Overflow with detail sheet at {w}x{h}"
                box = page.locator(".detail-sheet").bounding_box()
                assert box["y"] + box["height"] >= h - 4, f"Sheet not bottom-aligned at {w}x{h}: {box}"
            print("11. Responsive layout checks (390 / 1280 / 1536) passed with zero overflow")

            assert len(page_errors) == 0, f"Uncaught page errors: {page_errors}"
            print("12. Zero uncaught page errors!")
            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.copy2(backup_db, DB_PATH)
        shutil.rmtree(backup_dir, ignore_errors=True)
        print("Cleaned up server and restored original data.db")


if __name__ == "__main__":
    main()
