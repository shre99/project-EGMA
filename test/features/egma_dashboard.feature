Feature: EGMA Order Dashboard

  As an authenticated admin user
  I want to search, filter, sort, paginate, inspect, create, and update orders
  So that I can manage customer orders reliably

  Scenario: Verify EGMA dashboard is displayed
    Given the admin is logged in to EGMA
    Then the dashboard should be visible
    And the order table should be displayed

  Scenario: Verify summary cards and initial pagination state are displayed
    Given the admin is logged in to EGMA
    Then the summary cards should show non-zero totals
    And the pagination info should show the first page of orders
    And the previous page button should be disabled
    And the next page button should be enabled

  Scenario: Search for an existing order
    Given the admin is logged in to EGMA
    When the user searches for order ID "EGMA1006"
    Then the order "EGMA1006" should be displayed

  Scenario: Search case-insensitively with a single space
    Given the admin is logged in to EGMA
    When the user searches for order ID "egma 1006"
    Then the order "EGMA1006" should be displayed
    And the visible order count should be "1 orders"

  Scenario: Show empty state when search matches no orders
    Given the admin is logged in to EGMA
    When the user searches for order ID "EGMA999999"
    Then the empty table message "No orders found" should be displayed
    And the visible order count should be "0 orders"
    And the pagination info should read "Showing 0 of 0 orders"
    And the next page button should be disabled

  Scenario Outline: Reject invalid search input
    Given the admin is logged in to EGMA
    When the user searches for order ID "<query>"
    Then the search validation error should be displayed
    And the empty table message "Invalid search input" should be displayed
    And the visible order count should be "Invalid input"

    Examples:
      | query      |
      | EGMA-1001  |
      | EGMA  1001 |
      | !@#        |

  Scenario: Clear search restores the full order list
    Given the admin is logged in to EGMA
    When the user searches for order ID "EGMA1006"
    Then the visible order count should be "1 orders"
    When the admin clears the search using the clear search button
    Then the search input should be empty
    And the order table should display 10 rows

  Scenario: Filter orders by lens type and status
    Given the admin is logged in to EGMA
    When the admin filters orders by lens type "Single Vision" and status "New"
    Then all visible rows should match lens type "Single Vision" and status "New"

  Scenario: Clear Filters resets search and dropdown filters
    Given the admin is logged in to EGMA
    When the user searches for order ID "EGMA1001"
    And the admin filters orders by lens type "Single Vision" and status "New"
    And the admin clicks Clear Filters
    Then the search input should be empty
    And the lens and status filters should be reset
    And the order table should display 10 rows

  Scenario: Toggle sorting direction on Order ID and Store columns
    Given the admin is logged in to EGMA
    When the admin sorts by "orderId"
    Then the "orderId" column should show "descending" sort direction
    And the first row should not be "EGMA1001"
    When the admin sorts by "orderId"
    Then the "orderId" column should show "ascending" sort direction
    And the first row should be "EGMA1001"
    When the admin sorts by "store"
    Then the "store" column should show "ascending" sort direction

  Scenario: Navigate pages with Next, page number, and Previous buttons
    Given the admin is logged in to EGMA
    When the admin clicks the next page button
    Then the pagination info should show items starting at 11
    And the previous page button should be enabled
    When the admin navigates to page 3
    Then the pagination info should show items starting at 21
    When the admin clicks the previous page button
    Then the pagination info should show items starting at 11

  Scenario: Disable Next button on the last page
    Given the admin is logged in to EGMA
    When the admin navigates to the last page
    Then the next page button should be disabled
    And the previous page button should be enabled

  Scenario: Change rows per page resets pagination to page 1
    Given the admin is logged in to EGMA
    When the admin clicks the next page button
    And the admin changes rows per page to 20
    Then the order table should display 20 rows
    And the pagination info should show items starting at 1

  Scenario: Inspect order details modal and close with Escape
    Given the admin is logged in to EGMA
    When the admin opens order details for "EGMA1001"
    Then the order details modal should display order "EGMA1001" and its status history
    When the admin presses Escape to close the modal
    Then the order details modal should be closed

  Scenario: Create, edit details, and update status of an order
    Given the admin is logged in to EGMA
    When the admin creates a "Progressive" order for store "pytest-bdd-store"
    Then the created order should appear in the table with status "New"
    When the admin opens details for the created order
    And the admin updates the order lens type to "Bifocal" and store to "pytest-edited-store"
    Then the dashboard notice should confirm "Order details saved."
    And the order details modal should show lens type "Bifocal" and store "pytest-edited-store"
    When the admin updates the modal status to "Processing"
    Then the dashboard notice should confirm "Order status updated."
    And the order details modal should show status history "New → Processing"

  Scenario: Reject blank store when creating an order
    Given the admin is logged in to EGMA
    When the admin attempts to create a "Single Vision" order with blank store "   "
    Then the create order validation error "Store is required." should be shown

  Scenario: Safely render script-like store names without XSS execution
    Given the admin is logged in to EGMA
    When the admin creates a "Office" order for store "<img src=x onerror=window.__egmaXss=1>"
    Then the created order should appear in the table with store "<img src=x onerror=window.__egmaXss=1>"
    And no script injection should have executed

  Scenario: Display validation error inside Order Details modal when saving blank store
    Given the admin is logged in to EGMA
    When the admin opens order details for "EGMA1001"
    And the admin attempts to save blank store "   " in order details
    Then the order details validation error "Store is required." should be shown inside the modal

  Scenario: Preserve unsaved detail edits when updating status and return focus on close
    Given the admin is logged in to EGMA
    When the admin creates a "Single Vision" order for store "pytest-focus-initial"
    And the admin opens details for the created order
    And the admin enters unsaved store "pytest-unsaved-store" and updates modal status to "Processing"
    Then the order details modal should show status history "New → Processing"
    And the order details store field should retain "pytest-unsaved-store"
    When the admin presses Escape to close the modal
    Then the order details modal should be closed
    And focus should return to the created order View button

  Scenario: Clear previous validation error and input when reopening Create Order modal
    Given the admin is logged in to EGMA
    When the admin attempts to create a "Single Vision" order with blank store "   "
    Then the create order validation error "Store is required." should be shown
    When the admin closes and reopens the Create Order modal
    Then the create order modal should have no validation error and an empty store field
