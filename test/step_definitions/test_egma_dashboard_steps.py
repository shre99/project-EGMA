import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

from test.pages.egma_dashboard_page import EGMADashboardPage


scenarios("../features/egma_dashboard.feature")
pytestmark = [pytest.mark.ui, pytest.mark.regression]


@pytest.fixture
def dashboard_context() -> dict[str, object]:
    return {}


@given("the admin is logged in to EGMA", target_fixture="open_egma_dashboard")
def open_egma_dashboard(authenticated_page):
    dashboard = EGMADashboardPage(authenticated_page)
    dashboard.open()
    expect(dashboard.dashboard_heading).to_be_visible()
    expect(dashboard.order_rows.first).to_be_visible()
    return dashboard


@when(parsers.parse('the user searches for order ID "{order_id}"'))
def search_order(open_egma_dashboard, order_id):
    open_egma_dashboard.search_order(order_id)


@when("the admin clears the search using the clear search button")
def clear_search_button(open_egma_dashboard):
    open_egma_dashboard.clear_search()


@when(
    parsers.parse(
        'the admin filters orders by lens type "{lens_type}" and status "{status}"'
    )
)
def filter_orders(open_egma_dashboard, lens_type, status):
    open_egma_dashboard.filter_by_lens_and_status(lens_type, status)


@when("the admin clicks Clear Filters")
def click_clear_filters(open_egma_dashboard):
    open_egma_dashboard.clear_filters()


@when(parsers.parse('the admin sorts by "{sort_key}"'))
def sort_by_column(open_egma_dashboard, sort_key):
    open_egma_dashboard.sort_by(sort_key)


@when("the admin clicks the next page button")
def click_next_page(open_egma_dashboard):
    open_egma_dashboard.go_to_next_page()


@when("the admin clicks the previous page button")
def click_previous_page(open_egma_dashboard):
    open_egma_dashboard.go_to_previous_page()


@when(parsers.parse("the admin navigates to page {page_number:d}"))
def navigate_to_page(open_egma_dashboard, page_number):
    open_egma_dashboard.go_to_page(page_number)


@when("the admin navigates to the last page")
def navigate_to_last_page(open_egma_dashboard):
    last_page_button = open_egma_dashboard.pagination_controls.locator(
        "button:not(:has-text('Previous')):not(:has-text('Next'))"
    ).last
    last_page_button.click()


@when(parsers.parse("the admin changes rows per page to {size:d}"))
def change_page_size(open_egma_dashboard, size):
    open_egma_dashboard.select_page_size(size)


@when(parsers.parse('the admin opens order details for "{order_id}"'))
def open_order_details(open_egma_dashboard, order_id):
    open_egma_dashboard.open_order_details(order_id)


@when("the admin presses Escape to close the modal")
def press_escape_key(open_egma_dashboard):
    open_egma_dashboard.page.keyboard.press("Escape")


@when(parsers.parse('the admin creates a "{lens_type}" order for store "{store}"'))
def create_order_for_store(
    open_egma_dashboard,
    test_data_cleanup,
    dashboard_context,
    lens_type,
    store,
):
    open_egma_dashboard.open_create_order_dialog()
    expect(open_egma_dashboard.create_order_dialog).to_be_visible()
    open_egma_dashboard.create_order(lens_type, store)
    expect(open_egma_dashboard.search_input).to_have_value(re.compile(r"^EGMA\d+$"))
    order_id = open_egma_dashboard.search_input.input_value()
    test_data_cleanup(order_id)
    dashboard_context["created_order_id"] = order_id


@when(
    parsers.parse(
        'the admin attempts to create a "{lens_type}" order with blank store "{store}"'
    )
)
def attempt_create_order_blank_store(open_egma_dashboard, lens_type, store):
    open_egma_dashboard.open_create_order_dialog()
    expect(open_egma_dashboard.create_order_dialog).to_be_visible()
    open_egma_dashboard.create_order(lens_type, store)


@when("the admin opens details for the created order")
def open_created_order_details(open_egma_dashboard, dashboard_context):
    order_id = str(dashboard_context["created_order_id"])
    open_egma_dashboard.open_order_details(order_id)
    expect(open_egma_dashboard.order_details_dialog).to_be_visible()


@when(
    parsers.parse(
        'the admin updates the order lens type to "{lens_type}" and store to "{store}"'
    )
)
def update_created_order_details(open_egma_dashboard, lens_type, store):
    open_egma_dashboard.update_order_details(lens_type, store)


@when(parsers.parse('the admin updates the modal status to "{status}"'))
def update_modal_status(open_egma_dashboard, status):
    open_egma_dashboard.update_order_status(status)


@when(parsers.parse('the admin attempts to save blank store "{store}" in order details'))
def attempt_save_blank_store_in_details(open_egma_dashboard, store):
    open_egma_dashboard.edit_store.fill(store)
    open_egma_dashboard.save_details_button.click()


@when(
    parsers.parse(
        'the admin enters unsaved store "{store}" and updates modal status to "{status}"'
    )
)
def enter_unsaved_store_and_update_status(open_egma_dashboard, store, status):
    open_egma_dashboard.edit_store.fill(store)
    open_egma_dashboard.update_order_status(status)


@when("the admin closes and reopens the Create Order modal")
def close_and_reopen_create_order_modal(open_egma_dashboard):
    open_egma_dashboard.close_create_order_dialog()
    expect(open_egma_dashboard.create_order_dialog).to_be_hidden()
    open_egma_dashboard.open_create_order_dialog()
    expect(open_egma_dashboard.create_order_dialog).to_be_visible()


@then("the dashboard should be visible")
def verify_dashboard(open_egma_dashboard):
    expect(open_egma_dashboard.dashboard_heading).to_be_visible()


@then("the order table should be displayed")
def verify_order_table(open_egma_dashboard):
    expect(open_egma_dashboard.order_table).to_be_visible()


@then("the summary cards should show non-zero totals")
def verify_summary_cards_nonzero(open_egma_dashboard):
    expect(open_egma_dashboard.total_orders).to_have_text(re.compile(r"^[1-9]\d*$"))
    expect(open_egma_dashboard.new_orders).to_have_text(re.compile(r"^\d+$"))
    expect(open_egma_dashboard.processing_orders).to_have_text(re.compile(r"^\d+$"))
    expect(open_egma_dashboard.delivered_orders).to_have_text(re.compile(r"^\d+$"))


@then("the pagination info should show the first page of orders")
def verify_first_page_pagination(open_egma_dashboard):
    expect(open_egma_dashboard.pagination_info).to_have_text(
        re.compile(r"^Showing 1-10 of \d+ orders$")
    )


@then("the previous page button should be disabled")
def verify_previous_disabled(open_egma_dashboard):
    expect(open_egma_dashboard.previous_page_button).to_be_disabled()


@then("the previous page button should be enabled")
def verify_previous_enabled(open_egma_dashboard):
    expect(open_egma_dashboard.previous_page_button).to_be_enabled()


@then("the next page button should be enabled")
def verify_next_enabled(open_egma_dashboard):
    expect(open_egma_dashboard.next_page_button).to_be_enabled()


@then("the next page button should be disabled")
def verify_next_disabled(open_egma_dashboard):
    expect(open_egma_dashboard.next_page_button).to_be_disabled()


@then(parsers.parse('the order "{order_id}" should be displayed'))
def verify_searched_order(open_egma_dashboard, order_id):
    expect(open_egma_dashboard.order_row(order_id)).to_be_visible()


@then(parsers.parse('the visible order count should be "{expected_text}"'))
def verify_visible_order_count(open_egma_dashboard, expected_text):
    expect(open_egma_dashboard.order_count).to_have_text(expected_text)


@then(parsers.parse('the empty table message "{message}" should be displayed'))
def verify_empty_table_message(open_egma_dashboard, message):
    expect(open_egma_dashboard.order_rows).to_have_count(1)
    expect(open_egma_dashboard.order_rows.first).to_have_text(message)


@then(parsers.parse('the pagination info should read "{expected_text}"'))
def verify_exact_pagination_info(open_egma_dashboard, expected_text):
    expect(open_egma_dashboard.pagination_info).to_have_text(expected_text)


@then("the search validation error should be displayed")
def verify_search_validation_error(open_egma_dashboard):
    expect(open_egma_dashboard.search_error).to_contain_text(
        "Use letters or numbers and at most one space"
    )


@then("the search input should be empty")
def verify_search_input_empty(open_egma_dashboard):
    expect(open_egma_dashboard.search_input).to_have_value("")


@then("the lens and status filters should be reset")
def verify_filters_reset(open_egma_dashboard):
    expect(open_egma_dashboard.lens_filter).to_have_value("")
    expect(open_egma_dashboard.status_filter).to_have_value("")


@then(parsers.parse("the order table should display {row_count:d} rows"))
def verify_table_row_count(open_egma_dashboard, row_count):
    expect(open_egma_dashboard.order_rows).to_have_count(row_count)


@then(
    parsers.parse(
        'all visible rows should match lens type "{lens_type}" and status "{status}"'
    )
)
def verify_filtered_rows(open_egma_dashboard, lens_type, status):
    rows = open_egma_dashboard.order_rows
    expect(rows.first.locator("td").nth(1)).to_have_text(lens_type)
    expect(rows.first.locator("td").nth(2)).to_have_text(status)
    count = rows.count()
    assert count > 0
    for index in range(count):
        row = rows.nth(index)
        expect(row.locator("td").nth(1)).to_have_text(lens_type)
        expect(row.locator("td").nth(2)).to_have_text(status)


@then(parsers.parse('the "{sort_key}" column should show "{direction}" sort direction'))
def verify_sort_direction(open_egma_dashboard, sort_key, direction):
    expect(open_egma_dashboard.sort_button(sort_key)).to_have_attribute(
        "aria-sort", direction
    )


@then(parsers.parse('the first row should be "{order_id}"'))
def verify_first_row_is(open_egma_dashboard, order_id):
    expect(open_egma_dashboard.order_rows.first.locator("td").first).to_have_text(
        order_id
    )


@then(parsers.parse('the first row should not be "{order_id}"'))
def verify_first_row_is_not(open_egma_dashboard, order_id):
    expect(open_egma_dashboard.order_rows.first.locator("td").first).not_to_have_text(
        order_id
    )


@then(parsers.parse("the pagination info should show items starting at {start_item:d}"))
def verify_pagination_starts_at(open_egma_dashboard, start_item):
    expect(open_egma_dashboard.pagination_info).to_have_text(
        re.compile(rf"^Showing {start_item}-\d+ of \d+ orders$")
    )


@then(
    parsers.parse(
        'the order details modal should display order "{order_id}" and its status history'
    )
)
def verify_order_details_modal_contents(open_egma_dashboard, order_id):
    expect(open_egma_dashboard.order_details_dialog).to_be_visible()
    expect(open_egma_dashboard.order_details_dialog).to_contain_text(order_id)
    expect(open_egma_dashboard.status_history_items.first).to_be_visible()


@then("the order details modal should be closed")
def verify_order_details_modal_closed(open_egma_dashboard):
    expect(open_egma_dashboard.order_details_dialog).to_be_hidden()


@then(parsers.parse('the created order should appear in the table with status "{status}"'))
def verify_created_order_with_status(
    open_egma_dashboard,
    dashboard_context,
    status,
):
    order_id = str(dashboard_context["created_order_id"])
    row = open_egma_dashboard.order_row(order_id)
    expect(row).to_be_visible()
    expect(row).to_contain_text(status)


@then(parsers.parse('the created order should appear in the table with store "{store}"'))
def verify_created_order_with_store(
    open_egma_dashboard,
    dashboard_context,
    store,
):
    order_id = str(dashboard_context["created_order_id"])
    row = open_egma_dashboard.order_row(order_id)
    expect(row).to_be_visible()
    expect(row.locator("td").nth(3)).to_have_text(store)


@then(parsers.parse('the dashboard notice should confirm "{expected_text}"'))
def verify_dashboard_notice(open_egma_dashboard, expected_text):
    expect(open_egma_dashboard.dashboard_notice).to_be_visible()
    expect(open_egma_dashboard.dashboard_notice).to_have_text(expected_text)


@then(
    parsers.parse(
        'the order details modal should show lens type "{lens_type}" and store "{store}"'
    )
)
def verify_modal_lens_and_store(open_egma_dashboard, lens_type, store):
    expect(open_egma_dashboard.edit_lens_type).to_have_value(lens_type)
    expect(open_egma_dashboard.edit_store).to_have_value(store)


@then(parsers.parse('the order details modal should show status history "{transition}"'))
def verify_modal_status_history_text(open_egma_dashboard, transition):
    expect(open_egma_dashboard.order_details_dialog).to_contain_text(transition)


@then(parsers.parse('the create order validation error "{message}" should be shown'))
def verify_create_order_error(open_egma_dashboard, message):
    expect(open_egma_dashboard.create_order_error).to_be_visible()
    expect(open_egma_dashboard.create_order_error).to_have_text(message)


@then("no script injection should have executed")
def verify_no_xss_executed(open_egma_dashboard):
    assert open_egma_dashboard.page.evaluate("() => window.__egmaXss === undefined")


@then(
    parsers.parse(
        'the order details validation error "{message}" should be shown inside the modal'
    )
)
def verify_order_details_error(open_egma_dashboard, message):
    expect(open_egma_dashboard.order_details_error).to_be_visible()
    expect(open_egma_dashboard.order_details_error).to_have_text(message)


@then(parsers.parse('the order details store field should retain "{expected_store}"'))
def verify_order_details_store_retained(open_egma_dashboard, expected_store):
    expect(open_egma_dashboard.edit_store).to_have_value(expected_store)


@then("focus should return to the created order View button")
def verify_focus_returned_to_view_button(open_egma_dashboard, dashboard_context):
    order_id = str(dashboard_context["created_order_id"])
    view_button = open_egma_dashboard.order_row(order_id).get_by_role(
        "button", name="View", exact=True
    )
    expect(view_button).to_be_focused()


@then("the create order modal should have no validation error and an empty store field")
def verify_clean_create_order_modal(open_egma_dashboard):
    expect(open_egma_dashboard.create_order_error).to_be_hidden()
    expect(open_egma_dashboard.create_store).to_have_value("")
