#!/usr/bin/env python3
"""Exercise the real local pilot through Chromium; invoke via scripts/cloud-browser-test.sh."""

import base64
import hashlib
import json
import os
import re
import shutil
import sys
import traceback
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / ".local" / "browser-evidence"
STAGING = ROOT / ".local" / f"browser-proof-{uuid4().hex[:12]}"
BASE = "http://127.0.0.1:5173"
PASSWORD = os.environ.get("DEMO_ADMIN_PASSWORD", "")
STEP = "startup"
TOKEN_MARKER = re.compile(r"(?i)(token=)[A-Za-z0-9_%.-]+")
VALID_CODE = re.compile(r"^([AB]0[1-6]) .+, Available$")
OUTCOME = []


def report(name):
    OUTCOME.append(name)
    print(f"PASS {name}", flush=True)


def navigate(page, label):
    page.get_by_role("link", name=label, exact=True).or_(
        page.get_by_role("button", name=label, exact=True)
    ).first.click()


def shot(page, name):
    page.screenshot(path=STAGING / name, animations="disabled", full_page=True)


def login_admin(page):
    page.set_default_timeout(9000)
    page.goto(BASE)
    page.get_by_role("button", name="Career Office", exact=True).click()
    page.get_by_label("Administrator username").fill("demo-admin")
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_role("navigation").first).to_be_visible()
    auth = page.request.get(f"{BASE}/api/auth/session/").json()
    assert auth["user"]["role"] == "admin"
    report("Admin signed in with seeded credentials and real database session")


def create_company(page, name):
    navigate(page, "Partners & access")
    page.get_by_role("button", name="Companies", exact=True).click()
    form = page.locator("form").filter(
        has=page.get_by_role("button", name="Create company", exact=True)
    )
    form.get_by_label("Company name").fill(name)
    with page.expect_response(
        lambda r: r.url.endswith("/api/companies/") and r.request.method == "POST"
    ) as response:
        form.get_by_role("button", name="Create company", exact=True).click()
    assert response.value.status == 201


def invite(page, company, email):
    navigate(page, "Partners & access")
    page.get_by_role("button", name="Invitations", exact=True).click()
    invite_card = page.locator("form").filter(
        has=page.get_by_role("button", name="Send invitation")
    )
    invite_card.get_by_role("combobox").select_option(label=company)
    invite_card.get_by_label("Approved email").fill(email)
    with page.expect_response(
        lambda r: r.url.endswith("/api/invitations/") and r.request.method == "POST"
    ) as response:
        invite_card.get_by_role("button", name="Send invitation").click()
    assert response.value.status == 201, (
        f"Invitation returned HTTP {response.value.status}"
    )


def accept_inbox(page, email):
    page.set_default_timeout(9000)
    page.goto(f"{BASE}/demo-mail/")
    expect(page.get_by_role("heading", name="Local test mailbox")).to_be_visible()
    link = (
        page.get_by_role("listitem")
        .filter(has_text=email)
        .first.get_by_role("link", name="Open verification link")
    )
    link.click()
    page.get_by_role("button", name="Verify and sign in").click()
    expect(page.get_by_role("heading", name="Explore the floor plan")).to_be_visible()
    auth = page.request.get(f"{BASE}/api/auth/session/").json()
    assert auth["user"]["role"] == "partner" and auth["user"]["email"] == email
    assert "token=" not in page.url
    return auth["user"]["company_id"]


def booth(page, code):
    return page.get_by_role("button", name=re.compile(rf"^{re.escape(code)} "))


def select_available(page):
    loc = page.get_by_role("button", name=VALID_CODE).first
    expect(loc).to_be_visible()
    label = loc.get_attribute("aria-label")
    match = VALID_CODE.fullmatch(label or "")
    assert match
    return match.group(1)


def request_booth(page, code, note, selection):
    choice = booth(page, code)
    if selection == "keyboard":
        choice.focus()
        page.keyboard.press("Space")
        expect(choice).to_have_attribute("aria-pressed", "true")
    elif selection == "touch":
        choice.tap()
    else:
        choice.click()
    details = page.get_by_role("complementary", name="Selected booth details")
    details.get_by_label(re.compile("^Note to Career Office")).fill(note)
    with page.expect_response(
        lambda r: r.url.endswith("/api/bookings/") and r.request.method == "POST"
    ) as response:
        details.get_by_role("button", name="Request booth").click()
    assert response.value.status == 201, (
        f"Booking request returned HTTP {response.value.status}"
    )
    return response.value.json()


def show_requests(page, code, status):
    navigate(page, "My requests")
    card = (
        page.get_by_role("article")
        .filter(has=page.get_by_role("heading", name=code, exact=True))
        .first
    )
    expect(card.get_by_text(status, exact=True)).to_be_visible()
    return card


def photo_payload(page, label, fill):
    data = page.evaluate(
        """([label, fill]) => {
            const canvas = document.createElement('canvas');
            canvas.width = 480; canvas.height = 270;
            const ctx = canvas.getContext('2d');
            ctx.fillStyle = fill; ctx.fillRect(0, 0, 480, 270);
            ctx.strokeStyle = "#c8e0da"; ctx.lineWidth = 3;
            ctx.strokeRect(16, 16, 448, 238);
            ctx.fillStyle = "#fff"; ctx.textAlign = "center";
            ctx.font = "bold 26px sans-serif"; ctx.fillText("USEK · Pilot fixture", 240, 117);
            ctx.font = "16px sans-serif"; ctx.fillText(label, 240, 154);
            return canvas.toDataURL("image/png").split(",")[1];
        }""",
        [label, fill],
    )
    return {
        "name": "illustrative-booth.png",
        "mimeType": "image/png",
        "buffer": base64.b64decode(data),
    }


def drag(page, target, dx, dy):
    box = target.bounding_box()
    assert box, "The SVG drag target is not visible"
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + dx, y + dy, steps=8)
    page.mouse.up()


def editor_flow(admin, partner, fair_id, tag):
    navigate(admin, "Map editor")
    expect(admin.get_by_label("Interactive floor plan")).to_be_visible()
    admin.get_by_role("button", name="Add booth").click()
    temporary_code = f"QA-{tag.upper()}"
    admin.get_by_label("Booth code").fill(temporary_code)
    admin.get_by_label("Booth name").fill("Illustrative display booth")
    admin.get_by_label("Booth description").fill(
        "Original browser test fixture, not a campus photograph."
    )
    for label, value in {
        "Position X": "173",
        "Position Y": "285",
        "Width": "40",
        "Height": "40",
    }.items():
        admin.get_by_label(label, exact=True).fill(value)
    code_field = admin.get_by_label("Booth code", exact=True)
    code_field.fill("INVALID?")
    assert code_field.evaluate("input => input.validity.patternMismatch")
    code_field.fill(temporary_code)
    expect(admin.get_by_text("Unsaved changes", exact=True)).to_be_visible()
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/fairs/{fair_id}/booths/")
            and r.request.method == "POST"
        )
    ) as add:
        admin.get_by_role("button", name="Save booth").click()
    assert add.value.status == 201
    item = add.value.json()
    target = booth(admin, temporary_code)
    expect(target).to_have_attribute("aria-pressed", "true")
    current_name = admin.get_by_label("Booth name")
    current_name.fill("Unsaved demonstration text")
    admin.once("dialog", lambda dialog: dialog.dismiss())
    with admin.expect_event("dialog") as warning:
        navigate(admin, "Overview")
    assert "unsaved" in warning.value.message.lower()
    expect(admin).to_have_url(re.compile(r"#map-editor$"))
    expect(admin.get_by_role("heading", name="Map editor", exact=True)).to_be_visible()
    expect(current_name).to_have_value("Unsaved demonstration text")
    current_name.fill("Illustrative display booth")
    target.scroll_into_view_if_needed()
    # Move horizontally toward the free edge; then resize toward the right.
    drag(admin, target.locator("rect").first, 8, 0)
    assert int(admin.get_by_label("Position X").input_value()) != item["x"]
    drag(admin, target.locator(".resize-handle"), 8, 8)
    assert int(admin.get_by_label("Width", exact=True).input_value()) > item["w"]
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/booths/{item['id']}/") and r.request.method == "PATCH"
        )
    ) as save:
        admin.get_by_role("button", name="Save booth").click()
    assert save.value.status == 200
    moved = save.value.json()
    assert (moved["x"], moved["w"]) != (item["x"], item["w"])
    shot(admin, "05-admin-map-editor.png")
    admin.get_by_label("Booth photograph").set_input_files(
        photo_payload(admin, "Illustrative only", "#263f46")
    )
    admin.get_by_label("Photo description", exact=True).last.fill(
        "Illustrative booth graphic"
    )
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/booths/{item['id']}/photos/")
            and r.request.method == "POST"
        )
    ) as upload:
        admin.get_by_role("button", name="Upload photo").click()
    assert upload.value.status == 201
    photo = upload.value.json()
    expect(admin.get_by_alt_text("Illustrative booth graphic")).to_be_visible()
    admin.get_by_label("Replace photo file").set_input_files(
        photo_payload(admin, "Updated illustrative graphic", "#334c60")
    )
    admin.get_by_label("Photo description", exact=True).first.fill(
        "Updated illustrative booth graphic"
    )
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/photos/{photo['id']}/")
            and r.request.method == "PATCH"
        )
    ) as replace:
        admin.get_by_role("button", name="Save photo changes").click()
    assert replace.value.status == 200
    admin.get_by_role("button", name="Preview partner map").click()
    booth(admin, temporary_code).click()
    expect(admin.get_by_alt_text("Updated illustrative booth graphic")).to_be_visible()
    partner.reload()
    booth(partner, temporary_code).click()
    image = partner.get_by_alt_text("Updated illustrative booth graphic")
    expect(image).to_be_visible()
    assert image.evaluate("img => img.complete && img.naturalWidth > 0")
    shot(partner, "06-partner-photo.png")
    anon = admin.context.browser.new_context(base_url=BASE)
    try:
        assert anon.request.get(photo["url"]).status in {403, 404}
    finally:
        anon.close()
    admin.get_by_role("button", name="Back to editing").click()
    admin.get_by_role("button", name="Remove photo", exact=True).click()
    dialog = admin.get_by_role("dialog", name="Remove this photo?")
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/photos/{photo['id']}/")
            and r.request.method == "DELETE"
        )
    ) as removal:
        dialog.get_by_role("button", name="Remove photo", exact=True).click()
    assert removal.value.status == 204
    # Remove the booth generated by this test only; booked seed booths stay intact.
    admin.get_by_role("button", name="Remove booth", exact=True).click()
    dialogue = admin.get_by_role("dialog", name="Remove this booth?")
    with admin.expect_response(
        lambda r: (
            r.url.endswith(f"/api/booths/{item['id']}/")
            and r.request.method == "DELETE"
        )
    ) as removal:
        dialogue.get_by_role("button", name="Remove booth", exact=True).click()
    assert removal.value.status == 204
    expect(booth(admin, temporary_code)).to_have_count(0)
    report(
        "Visual editor added, dragged, resized, saved, previewed and removed a new booth; protected photos uploaded, replaced and removed"
    )


def reserve_other_booth(admin, mobile, fair, company):
    navigate(admin, "Bookings")
    form = admin.locator("form").filter(
        has=admin.get_by_role("button", name="Review reservation")
    )
    data = admin.request.get(f"{BASE}/api/fairs/{fair}/booths/").json()
    target = next(row for row in data if row["status"] == "available")
    form.get_by_role("combobox").nth(0).select_option(str(target["id"]))
    form.get_by_role("combobox").nth(1).select_option(str(company))
    form.get_by_label(re.compile("^Reservation note")).fill(
        "Confirmed by direct reservation."
    )
    form.get_by_role("button", name="Review reservation").click()
    form.get_by_role("button", name=f"Reserve {target['code']}", exact=True).click()
    dialog = admin.get_by_role("dialog", name="Confirm direct reservation?")
    with admin.expect_response(
        lambda r: r.url.endswith("/api/bookings/reserve/")
    ) as response:
        dialog.get_by_role("button", name="Confirm reservation").click()
    assert response.value.status == 201
    mobile.reload()
    card = show_requests(mobile, target["code"], "Confirmed")
    expect(card.get_by_text("Confirmed by direct reservation.")).to_be_visible()
    report(
        "Admin created a separate direct reservation through the UI and the partner saw it"
    )


def mobile_admin_layout(admin):
    admin.set_viewport_size({"width": 412, "height": 839})
    for nav, heading in {
        "Overview": "Admin overview",
        "Map editor": "Map editor",
        "Bookings": "Booking requests",
        "Partners & access": "Partners & access",
        "Audit trail": "Audit trail",
    }.items():
        navigate(admin, nav)
        expect(
            admin.get_by_role("heading", name=heading, exact=True).first
        ).to_be_visible()
        assert admin.evaluate("document.documentElement.scrollWidth === innerWidth"), (
            f"{heading} exceeds narrow viewport"
        )
    report(
        "Five Career Office screens opened at 412 CSS pixels without page-level horizontal overflow"
    )


def revoke(admin, mobile, email):
    navigate(admin, "Partners & access")
    row = admin.get_by_role("article").filter(
        has=admin.get_by_role("heading", name=email, exact=True)
    )
    row.get_by_role("button", name="Revoke access", exact=True).click()
    dialog = admin.get_by_role("dialog", name="Revoke partner access?")
    with admin.expect_response(
        lambda r: "/api/invitations/" in r.url and r.request.method == "PATCH"
    ) as response:
        dialog.get_by_role("button", name="Revoke access", exact=True).click()
    assert response.value.status == 200
    assert mobile.request.get(f"{BASE}/api/bookings/").status == 403
    report(
        "Revoking an email through the UI immediately blocked its existing browser session"
    )


def run():
    global STEP
    database = os.environ.get("PGDATABASE", "")
    if not PASSWORD or not re.fullmatch(r"career_e2e_[0-9a-f]{12}", database):
        raise ValueError(
            "Only invoke this harness using a fresh project-local browser test database."
        )
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    STAGING.mkdir()
    with sync_playwright() as pw:
        executable = os.environ.get("PORTAL_CHROMIUM")
        browser = pw.chromium.launch(executable_path=executable or None)
        admin = browser.new_page(
            viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
        )
        partner = browser.new_page(
            viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
        )
        mobile = browser.new_page(**pw.devices["Pixel 7"], reduced_motion="reduce")
        try:
            STEP = "health"
            ready = admin.request.get(f"{BASE}/api/health/")
            assert ready.ok, f"Health route reported HTTP {ready.status}"
            STEP = "login"
            login_admin(admin)
            STEP = "invitations"
            tag = uuid4().hex[:8]
            first_company, second_company = "Northstar Analytics", "Cedarline Robotics"
            first_email, second_email = (
                f"{company}.{tag}@career-e2e.test"
                for company in ("northstar", "cedarline")
            )
            assert admin.request.get(f"{BASE}/api/bookings/").json() == []
            assert admin.request.get(f"{BASE}/api/companies/").json() == []
            assert "Local demonstration" not in admin.locator("body").inner_text()
            create_company(admin, first_company)
            create_company(admin, second_company)
            invite(admin, first_company, first_email)
            invite(admin, second_company, second_email)
            report(
                "Clean install has no bookings or companies; Career Office created both test companies and invited them through the UI"
            )
            STEP = "verification"
            first_id = accept_inbox(partner, first_email)
            second_id = accept_inbox(mobile, second_email)
            assert first_id != second_id
            report(
                "Both partners verified their approved company email through the real local mailbox"
            )
            STEP = "map keyboard and touch"
            code = select_available(partner)
            legend = partner.get_by_role("list", name="Availability legend")
            for state in ["Available", "Pending", "Booked"]:
                expect(legend.get_by_text(state, exact=True)).to_be_visible()
            floor_map = partner.get_by_label("Interactive floor plan")
            for label in [
                "Block A",
                "Block D",
                "Block C",
                "Main gate",
                "Gate walkway",
                "West junction",
                "Lawn",
                "01 D forecourt",
                "03 West square",
                "02 C lawn",
                "D–C intersection",
            ]:
                expect(floor_map.get_by_text(label, exact=True)).to_be_visible()
            assert len(floor_map.locator(".zone-fairground").all()) == 3
            assert len(floor_map.locator(".zone-divider").all()) == 3
            assert len(floor_map.locator(".zone-no_booths").all()) == 0
            groups = [
                floor_map.locator("[role=button][aria-label^='A']"),
                floor_map.locator("[role=button][aria-label^='B']"),
                floor_map.locator("[role=button][aria-label^='C']"),
            ]
            assert [g.count() for g in groups] == [9, 12, 5]
            report(
                "Three aligned fair areas render 9, 12 and 5 booths with a clear gate-to-intersection route"
            )
            assert (
                len(floor_map.locator("[role=button][aria-label$=', Available']").all())
                == 26
            )
            assert "Local demonstration" not in partner.locator("body").inner_text()
            assert "2027" not in partner.locator(".fair-meta").inner_text()
            shot(partner, "00-clean-campus-plan.png")
            initial_view = floor_map.get_attribute("viewBox")
            partner.get_by_role("button", name="Zoom in").click()
            assert floor_map.get_attribute("viewBox") != initial_view
            floor_map.focus()
            partner.keyboard.press("ArrowLeft")
            partner.get_by_role("button", name="Reset view").click()
            assert floor_map.get_attribute("viewBox") == initial_view
            STEP = "3D view"
            partner.get_by_role("button", name="3D view").click()
            assert floor_map.get_attribute("viewBox") != initial_view
            expect(booth(partner, code).locator("polygon")).to_have_count(2)
            booth(partner, code).focus()
            partner.keyboard.press("Enter")
            expect(booth(partner, code)).to_have_attribute("aria-pressed", "true")
            shot(partner, "07-partner-3d-desktop.png")
            a = request_booth(partner, code, "Desktop keyboard proof", "keyboard")
            show_requests(partner, code, "Pending")
            mobile.reload()
            expect(booth(mobile, code)).to_have_attribute(
                "aria-label", re.compile(r", Pending$")
            )
            assert mobile.evaluate(
                "document.documentElement.scrollWidth === innerWidth"
            ), "Phone map has horizontal overflow"
            mobile.get_by_role(
                "combobox", name=re.compile("^Jump to a booth")
            ).select_option(str(a["booth"]))
            expect(booth(mobile, code)).to_have_attribute("aria-pressed", "true")
            mobile.get_by_role("button", name="3D view").tap()
            expect(booth(mobile, code)).to_have_attribute("aria-pressed", "true")
            assert mobile.evaluate(
                "document.documentElement.scrollWidth === innerWidth"
            )
            shot(mobile, "08-partner-3d-mobile.png")
            b = request_booth(mobile, code, "Mobile touch proof", "touch")
            assert a["booth"] == b["booth"] and a["id"] != b["id"]
            show_requests(mobile, code, "Pending")
            assert mobile.evaluate(
                "document.documentElement.scrollWidth === innerWidth"
            ), "Phone viewport has horizontal overflow"
            report(
                "Desktop keyboard and mobile touch submitted real competing requests from the 3D view"
            )
            STEP = "protected backend access"
            assert mobile.request.get(f"{BASE}/api/bookings/{a['id']}/").status == 404
            assert mobile.request.get(f"{BASE}/api/audit/").status == 403
            report(
                "Partner browser session could not read another company request or administrative audit"
            )
            STEP = "approval"
            navigate(admin, "Bookings")
            card = admin.get_by_role("article").filter(
                has=admin.get_by_role(
                    "heading", name=f"{code} · {first_company}", exact=True
                )
            )
            expect(
                card.get_by_text("Desktop keyboard proof", exact=False)
            ).to_be_visible()
            card.get_by_label(re.compile("^Decision note")).fill(
                "Confirmed at the Career Office counter."
            )
            card.get_by_role("button", name="Approve", exact=True).click()
            dialog = admin.get_by_role("dialog", name="Approve this request?")
            with admin.expect_response(
                lambda r: r.url.endswith(f"/api/bookings/{a['id']}/decision/")
            ) as decision:
                dialog.get_by_role("button", name="Approve booking").click()
            assert decision.value.status == 200
            expect(card.get_by_text("Confirmed", exact=True)).to_be_visible()
            shot(admin, "03-admin-booking-review.png")
            partner.reload()
            expect(
                show_requests(partner, code, "Confirmed").get_by_text(
                    "Confirmed at the Career Office counter."
                )
            ).to_be_visible()
            mobile.reload()
            expect(
                show_requests(mobile, code, "Declined").get_by_text(
                    "Another request was confirmed for this booth."
                )
            ).to_be_visible()
            report(
                "Admin approved a request; winning partner saw confirmation, competitor saw decline"
            )
            STEP = "availability and conflict"
            navigate(partner, "Floor plan")
            booth(partner, code).click()
            expect(booth(partner, code)).to_have_attribute(
                "aria-label", re.compile(r", Booked$")
            )
            shot(partner, "01-partner-floor-plan-desktop.png")
            navigate(mobile, "Floor plan")
            booth(mobile, code).tap()
            expect(
                mobile.get_by_text(
                    "This booth is already booked. Choose another booth on the map."
                )
            ).to_be_visible()
            shot(mobile, "02-partner-floor-plan-mobile.png")
            csrf = admin.request.get(f"{BASE}/api/auth/session/").json()["csrfToken"]
            conflict = admin.request.post(
                f"{BASE}/api/bookings/reserve/",
                headers={"X-CSRFToken": csrf, "Origin": BASE},
                data={
                    "booth": a["booth"],
                    "company": second_id,
                    "note": "Conflict check",
                },
            )
            assert conflict.status == 409, (
                f"Conflicting reservation expected HTTP 409, got {conflict.status}"
            )
            all_bookings = admin.request.get(f"{BASE}/api/bookings/").json()
            assert (
                len(
                    [
                        v
                        for v in all_bookings
                        if v["booth"] == a["booth"] and v["status"] == "confirmed"
                    ]
                )
                == 1
            )
            report(
                "Booked status rendered on both viewports; duplicate direct reservation returned HTTP 409"
            )
            STEP = "audit and editor"
            navigate(admin, "Audit trail")
            expect(admin.get_by_role("heading", name="Audit trail")).to_be_visible()
            audit = admin.request.get(f"{BASE}/api/audit/").json()
            actions = {entry["action"] for entry in audit}
            assert {
                "access.invited",
                "booking.approved",
                "booking.auto_declined",
                "booking.conflict",
            } <= actions
            shot(admin, "04-admin-audit.png")
            report(
                "Live audit trail included approval, automatic decline and blocked booking"
            )
            STEP = "map editor and photo lifecycle"
            navigate(admin, "Map editor")
            booth(admin, code).click()
            expect(admin.get_by_label("Booth code", exact=True)).to_be_disabled()
            expect(admin.get_by_label("Position X", exact=True)).to_be_disabled()
            expect(admin.get_by_label("Booth name", exact=True)).to_be_enabled()
            editor_flow(admin, partner, a["fair"], tag)
            STEP = "direct reservation"
            reserve_other_booth(admin, mobile, a["fair"], second_id)
            STEP = "revoke partner access"
            revoke(admin, mobile, second_email)
            STEP = "mobile administration"
            mobile_admin_layout(admin)
            screenshot_digests = {}
            for path in sorted(STAGING.glob("*.png")):
                screenshot_digests[path.name] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
                shutil.copyfile(path, EVIDENCE / path.name)
            results = {
                "verified_at": datetime.now(UTC).isoformat(),
                "browser": f"Chromium {browser.version}",
                "database": f"PostgreSQL {os.environ.get('PORTAL_BROWSER_PG_VERSION', 'unknown')} / {database}",
                "browser_driver": f"Playwright {version('playwright')} / Python {sys.version.split()[0]}",
                "desktop": "1440 × 1000 CSS pixels",
                "mobile": "412 × 839 CSS pixels / Pixel 7 touchscreen emulation",
                "steps": OUTCOME,
                "screenshots_sha256": screenshot_digests,
            }
            (EVIDENCE / "browser-e2e.json").write_text(
                json.dumps(results, indent=2) + "\n", encoding="utf-8"
            )
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - redact potentially sensitive Playwright diagnostics at the CLI boundary
        text = "".join(traceback.format_exception(exc))
        if PASSWORD:
            text = text.replace(PASSWORD, "[redacted]")
        print(
            f"FAILED [{STEP}] {TOKEN_MARKER.sub(r'\1[redacted]', text)}",
            file=sys.stderr,
        )
        sys.exit(1)
