import re

from test.settings import EGMA_BASE_URL


class EGMADashboardPage:
    def __init__(self, page):
        self.page = page

        # -------------------------
        # Header & Notices
        # -------------------------
        self.dashboard_heading = page.get_by_role("heading", name="Order Dashboard")
        self.admin_name = page.locator("#adminName")
        self.logout_button = page.get_by_role("button", name="Log out")
        self.dashboard_notice = page.locator("#dashboardError")

        # -------------------------
        # Summary Cards
        # -------------------------
        self.total_orders = page.locator("#totalOrders")
        self.new_orders = page.locator("#newOrders")
        self.processing_orders = page.locator("#processingOrders")
        self.delivered_orders = page.locator("#deliveredOrders")

        # -------------------------
        # Search & Filter Locators
        # -------------------------
        self.filter_section = page.locator(".filter-section")
        self.search_input = self.filter_section.get_by_label(
            "Search Order ID", exact=True
        )
        self.clear_search_button = self.filter_section.get_by_role(
            "button", name="Clear search", exact=True
        )
        self.search_error = page.locator("#searchError")

        self.lens_filter = self.filter_section.get_by_label("Lens Type", exact=True)
        self.status_filter = self.filter_section.get_by_label(
            "Order Status", exact=True
        )
        self.clear_filters_button = self.filter_section.get_by_role(
            "button", name="Clear Filters", exact=True
        )

        # -------------------------
        # Order Table Locators
        # -------------------------
        self.order_table = page.get_by_role("table")
        self.order_rows = page.locator("#ordersTableBody tr")
        self.order_count = page.locator("#orderCount")
        self.table_loader = page.locator("#tableLoader")

        # -------------------------
        # Pagination Locators
        # -------------------------
        self.pagination_info = page.locator("#paginationInfo")
        self.page_size = page.get_by_label("Rows per page:", exact=True)
        self.pagination_controls = page.locator("#paginationControls")
        self.previous_page_button = self.pagination_controls.get_by_role(
            "button", name="Previous"
        )
        self.next_page_button = self.pagination_controls.get_by_role(
            "button", name="Next"
        )

        # -------------------------
        # Create Order Modal Locators
        # -------------------------
        self.create_order_button = page.get_by_role("button", name="Create order")
        self.create_order_dialog = page.get_by_role("dialog", name="Create Order")
        self.create_lens_type = self.create_order_dialog.get_by_label(
            "Lens Type", exact=True
        )
        self.create_store = self.create_order_dialog.get_by_label("Store", exact=True)
        self.create_order_error = page.locator("#createOrderError")
        self.close_create_order_button = self.create_order_dialog.get_by_role(
            "button", name="Close create order form"
        )

        # -------------------------
        # Order Details Modal Locators
        # -------------------------
        self.order_details_dialog = page.get_by_role("dialog", name="Order Details")
        self.order_details_error = page.locator("#orderDetailsError")
        self.close_order_details_button = self.order_details_dialog.get_by_role(
            "button", name="Close order details"
        )
        self.edit_lens_type = self.order_details_dialog.get_by_label(
            "Lens Type", exact=True
        )
        self.edit_store = self.order_details_dialog.get_by_label("Store", exact=True)
        self.edit_order_status = self.order_details_dialog.get_by_label(
            "Order Status", exact=True
        )
        self.save_details_button = self.order_details_dialog.get_by_role(
            "button", name="Save order details"
        )
        self.update_status_button = self.order_details_dialog.get_by_role(
            "button", name="Update status"
        )
        self.status_history_items = self.order_details_dialog.locator(
            ".status-history li"
        )

    # -------------------------
    # Page Actions
    # -------------------------
    def open(self):
        self.page.goto(f"{EGMA_BASE_URL}/index.html")

    def search_order(self, order_id: str):
        self.search_input.fill(order_id)

    def clear_search(self):
        self.clear_search_button.click()

    def filter_by_lens(self, lens_type: str):
        self.lens_filter.select_option(label=lens_type)

    def filter_by_status(self, status: str):
        self.status_filter.select_option(label=status)

    def filter_by_lens_and_status(self, lens_type: str, status: str):
        self.filter_by_lens(lens_type)
        self.filter_by_status(status)

    def clear_filters(self):
        self.clear_filters_button.click()

    def sort_button(self, sort_key: str):
        return self.order_table.locator(f"button.sort-button[data-sort='{sort_key}']")

    def sort_by(self, sort_key: str):
        self.sort_button(sort_key).click()

    def page_button(self, page_number: int):
        return self.pagination_controls.get_by_role(
            "button", name=str(page_number), exact=True
        )

    def select_page_size(self, size: int):
        self.page_size.select_option(value=str(size))

    def go_to_next_page(self):
        self.next_page_button.click()

    def go_to_previous_page(self):
        self.previous_page_button.click()

    def go_to_page(self, page_number: int):
        self.page_button(page_number).click()

    def get_order_count(self) -> str:
        return self.order_count.inner_text()

    def order_row(self, order_id: str):
        return self.order_rows.filter(has_text=order_id)

    def visible_order_ids(self) -> list[str]:
        return [
            text.strip()
            for text in self.order_rows.locator("td:nth-child(1)").all_inner_texts()
            if text.strip()
        ]

    def open_create_order_dialog(self):
        self.create_order_button.click()

    def close_create_order_dialog(self):
        self.close_create_order_button.click()

    def create_order(self, lens_type: str, store: str):
        self.create_lens_type.select_option(label=lens_type)
        self.create_store.fill(store)
        self.create_order_dialog.get_by_role(
            "button", name="Create order", exact=True
        ).click()

    def open_order_details(self, order_id: str):
        self.order_row(order_id).get_by_role("button", name="View").click()

    def close_order_details(self):
        self.close_order_details_button.click()

    def update_order_details(self, lens_type: str, store: str):
        self.edit_lens_type.select_option(label=lens_type)
        self.edit_store.fill(store)
        self.save_details_button.click()

    def update_order_status(self, status: str):
        self.edit_order_status.select_option(label=status)
        self.update_status_button.click()

    def log_out(self):
        self.logout_button.click()
