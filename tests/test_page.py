"""End-to-end checks of the page in the installed Chrome."""

import pytest
from conftest import SITE
from playwright.sync_api import expect, sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture
def first_visit(browser):
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((SITE / "index.html").as_uri())
    yield page
    page.close()
    assert not errors


@pytest.fixture
def page(first_visit):
    first_visit.click("#agree")
    return first_visit


def test_disclaimer_must_be_accepted(first_visit):
    page, terms = first_visit, first_visit.locator("#terms")
    expect(terms).to_be_visible()
    expect(terms).to_contain_text("alpha software")
    expect(terms).to_contain_text("no warranty")
    expect(page.locator("#agree")).to_be_focused()
    for _ in range(3):
        page.keyboard.press("Escape")
    page.mouse.click(5, 5)
    expect(terms).to_be_visible()
    page.reload()
    expect(terms).to_be_visible()
    page.click("#agree")
    expect(terms).to_be_hidden()
    page.reload()
    expect(terms).to_be_hidden()


def test_disclaimer_fits_a_phone(first_visit):
    first_visit.set_viewport_size({"width": 360, "height": 640})
    box = first_visit.locator("#agree").bounding_box()
    assert box["x"] >= 0 and box["y"] + box["height"] <= 640


def figures(page):
    return page.locator("#figs dd").all_inner_texts()


def test_default_figures(page):
    typical, average, *_, nothing, savings = figures(page)
    assert typical.startswith("3.50%") and "£350 won" in typical
    assert average.startswith("4.35%") and "£435" in average
    assert nothing.startswith("1 in 303")  # exp(120000 / 21000) = 303.2
    assert savings.startswith("28%") and "£457" in savings


def test_balance_changes_typical_but_not_average(page):
    for holding, typical in ((1_000, "0.00%"), (50_000, "3.80%")):
        page.fill("#hold1", str(holding))
        got = figures(page)
        assert got[0].startswith(typical)
        assert got[1].startswith("4.35%")


def test_higher_rate_tax_sets_allowance_and_net_interest(page):
    page.fill("#hold1", "50000")
    page.select_option("#tax1", "40")
    expect(page.locator("#psa1")).to_have_value("500")
    assert "£1,571" in figures(page)[4]
    assert figures(page)[4].startswith("77%")


def test_what_if_reset_and_impossible_fund(page):
    page.locator("#w-top").fill("30")
    expect(page.locator("#whatif")).to_be_visible()
    assert float(figures(page)[0].split("%")[0]) < 3.5
    assert figures(page)[1].startswith("4.35%")
    before = figures(page)
    page.locator("#w-rate").fill("1")
    expect(page.locator("#bad")).to_be_visible()
    assert figures(page) == before
    page.click("#reset")
    expect(page.locator("#whatif")).to_be_hidden()
    expect(page.locator("#bad")).to_be_hidden()
    assert figures(page)[0].startswith("3.50%")


def test_cross_check_rows_agree(page):
    rows = page.locator("#checks tbody tr")
    assert rows.count() == 11
    for row in rows.all():
        _, ours, theirs, _ = row.locator("td").all_inner_texts()
        assert ours == theirs


@pytest.mark.parametrize("holding", ["1", "25", "50000", "999999"])
@pytest.mark.parametrize("months", ["1", "240"])
def test_extremes_render(page, holding, months):
    page.fill("#srate", "15")
    page.select_option("#time", months)
    page.fill("#hold1", holding)
    assert "NaN" not in page.content() and "Infinity" not in page.content()
    assert len(figures(page)) == 5


@pytest.mark.parametrize("width", [360, 720])
def test_no_sideways_scroll(page, width):
    page.set_viewport_size({"width": width, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def set_people(page, *balances):
    for n, balance in enumerate(balances, 1):
        if not page.locator(f"#hold{n}").count():
            page.click("#add")
        page.fill(f"#hold{n}", str(balance))


def test_group_behaves_like_one_holder_of_the_total(page):
    set_people(page, 1000, 2000, 0, 3000, 4000, 0)
    got = figures(page)
    assert got[0].startswith("3.50%") and "£350 won" in got[0]
    assert "£435" in got[1]
    expect(page.locator("#total")).to_have_text("Total £10,000")
    expect(page.locator("#groupnote")).to_be_visible()
    expect(page.locator("#add")).to_be_disabled()


def test_zero_balances(page):
    page.fill("#hold1", "0")
    assert "Enter a balance" in figures(page)[0]
    expect(page.locator("#hist")).to_be_hidden()
    assert "NaN" not in page.content()
    page.click("#add")
    page.fill("#hold2", "10000")
    assert figures(page)[0].startswith("3.50%")
    expect(page.locator("#hist")).to_be_visible()
    expect(page.locator("#groupnote")).to_be_hidden()  # only one person holds bonds


def test_empty_box_counts_as_zero(page):
    page.fill("#hold1", "")
    assert "Enter a balance" in figures(page)[0]


def test_remove_keeps_the_others(page):
    set_people(page, 1000, 2000, 3000)
    page.click("[aria-label='Remove person 2']")
    assert [page.input_value(f"#hold{n}") for n in (1, 2)] == ["1000", "3000"]
    assert page.locator(".who").count() == 2


def test_each_person_has_their_own_tax(page):
    set_people(page, 50000, 50000)
    page.select_option("#tax1", "20")
    page.select_option("#tax2", "40")
    # Interest of £2,285 each: 1,000 + 80% of 1,285, and 500 + 60% of 1,785
    assert "£3,599" in figures(page)[4]


def test_six_full_accounts_at_extreme_settings(page):
    set_people(page, *[50000] * 6)
    page.select_option("#time", "240")
    page.locator("#w-odds").fill("15000")
    expect(page.locator("#bad")).to_be_hidden()
    assert figures(page)[1].startswith("4.35%") and "£261,000" in figures(page)[1]
    assert "NaN" not in page.content()


def test_tiny_chances_are_put_in_words(page):
    set_people(page, *[50000] * 6)
    assert figures(page)[3].startswith("Under 1 in a trillion")
    page.select_option("#time", "240")  # exp(-lambda) underflows to zero here
    assert figures(page)[3].startswith("Under 1 in a trillion")


def test_chart_click_respects_limits_and_zeros(page):
    set_people(page, 40000, 0, 10000)
    box = page.locator("#curve").bounding_box()
    page.locator("#curve").click(position={"x": box["width"] - 15, "y": 100})
    assert [page.input_value(f"#hold{n}") for n in (1, 2, 3)] == ["50000", "0", "50000"]
    page.locator("#curve").click(position={"x": box["width"] / 3, "y": 100})
    total = sum(int(page.input_value(f"#hold{n}")) for n in (1, 2, 3))
    assert page.locator("#total").inner_text() == f"Total £{total:,}"


def test_people_are_remembered_after_reload(page):
    set_people(page, 1000, 0, 3000)
    page.reload()
    assert [page.input_value(f"#hold{n}") for n in (1, 2, 3)] == ["1000", "0", "3000"]


def test_six_people_fit_a_phone(page):
    set_people(page, *[50000] * 6)
    page.set_viewport_size({"width": 360, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
