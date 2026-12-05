Entry 1
- Student(s): Teppei Onishi
- Artifact: tests/test_restaurants_(api.py, datap.py, repository.py, services.py)
- Label: AI-ASSISTED & AI-REVISED
- AI tool: Claude
- Purpose: Used to bounce ideas off of, then check if tests are correct/have good coverage
- Influence: Additional edge cases suggested by AI, & pointed out gaps in coverage
- Validation: Tests ran with no issues
- PR: #31

Entry 2
- Student(s): Vassilios Simeonidis
- Artifact: app/repositories/restaurant_repository.py and app/services.py
- Label: AI-REVISED
- AI tool: chatgpt
- Purpose: used as a learning tool for python. such as writing a function in C#/java or 
            sudo code when needed, then having it translate.
- Influence: ai assisted in creating the final product from a human base and then used to   understand python equivilants
- Validation: tests running with no issues, and code was double checked and later testing was implemented by teppei
- PR: Multiple

Entry 3
- Student(s): Chance Dreyer
- Artifact: /frontEnd
- Label: AI-assisted
- AI tool: chatgpt/claude
- Purpose: Used as a learning tool for python, javascript, html, and css. Had it help explain, breakdown, and layout what I needed to learn to solve the problem myself. Additionally used it to help parse console/terminal errors to understand what exactly the problem was
- Influence: Ai assisted in teaching material to allow the final product to be human made.
- Validation: Code all runs correctly and no errors are thrown to the frontend console when ran
- PR: Multiple

Entry 4
- Student: Rayan Cooper
- Artifact: app\schemas\health.py, app/api/routes/restaurants.py
- Label: AI-Assisted
- AI tool: ChatGPT
- Purpose: to understand what is requested of me and what YouTube sources I could use to learn what is required
- Influence: None, coded by myself
- Validation: tested and ensured the code was working and sufficient
- PR: #23

Entry 5
- Student: Rayan Cooper
- Artifact: app\schemas\customerschema.py, app/tests/test_customer_schema.py
- Label: AI-Assisted
- AI tool: Claude
- Purpose: To fix the tests written and ensure that they return errors accordingly
- Influence: Original code written myself, learned and used methods from Claude's fixes
- Validation: tested and ensured the code was working and sufficient
- PR: #58

Entry 6
- Student: Rayan Cooper
- Artifact: tests\test_customer_services.py, app\services\customer_services.py
- Label: AI-Assisted
- AI tool: Claude
- Purpose: To fix the tests written and ensure that they return errors accordingly
- Influence: Required assistance in the creation of the tests due to struggling to understand how certain things worked
- Validation: tested and ensured the code was working and sufficient
- PR: #63

Entry 7
- Student: Rayan Cooper
- Artifact: frontEnd\register.html
- Label: AI-Assisted
- AI tool: Claude
- Purpose: To teach and co-write html and create the requirements of the page
- Influence: Required assistance in the writing of html and what specific commands did
- Validation: Ensured that the page provided what was requested and made sure links worked
- PR: #66

Entry 8
- Student: Rayan Cooper
- Artifact: tests\test_auth_routes.py
- Label: AI-Assisted
- AI tool: Claude
- Purpose: To fix the tests written and ensure that they return errors accordingly
- Influence: Required assistance in the creation of the tests due to struggling to understand how certain things worked
- Validation: Ensured that each of the tests functioned as required
- PR: #70

Entry 9
- Student: Rayan Cooper
- Artifact: frontEnd\api.js, frontEnd\app.js, frontEnd\customer.html, frontEnd\restaurant.html
- Label: AI-Assisted
- AI tool: Claude
- Purpose: To write and update the API key/token for html files
- Influence: Couldn't understand why certain points weren't being reached and why the tokens were failing to go through
- Validation: Checked in browser using F12 and using network tools, alongside with setToken("abc123") in the terminal
- PR: #73

Entry 10
- Student: Rayan Cooper
- Artifact: frontEnd\login.js
- Label: AI-Assisted
- AI tool: Claude
- Purpose: Wrote the login.js code
- Influence: To write code required for login.html to run
- Validation: Ensured page ran as expected
- PR: #72

Entry 11
- Student: Rayan Cooper
- Artifact: frontEnd\Account.html, frontEnd\Account.js
- Label: AI-Assisted
- AI tool: Claude
- Purpose: Wrote the Account.js code
- Influence: To write code required for Account.html to run
- Validation: Ensured page ran as expected
- PR: #193

Entry 12
- Student: Rayan Cooper
- Artifact: frontEnd\restaurant.js
- Label: AI-generated
- AI tool: Claude
- Purpose: To create the required js file for restaurant.html in the correct format
- Influence: Wrote the restaurant-account.js code
- Validation: Ensured page ran as expected
- PR: #203

Entry 12
- Student: Rayan Cooper
- Artifact: app\services\restaurant_services.py, app\repositories\restaurant_repository.py, app\api\routes\customer_routes.py, app\api\routes\restaurants.py
- Label: AI-Assisted
- AI tool: Claude
- Purpose: Wasn't sure what and how to modify certain files to adjust according to the requirements and requested Claude to assist in uncertainty in my code
- Influence: Modified code and added required dependencies
- Validation: Tested and ensured that users cannot modify other users' restaurants
- PR: #203

Entry 13
- Student: Rayan Cooper
- Artifact: tests\test_resturaunts.py
- Label: AI-Assisted
- AI tool: Claude
- Purpose: Updated the necessary tests in order to account for tokens with signed in users
- Influence: Modified code and updated tests
- Validation: Ran all tests and passed as expected
- PR: #204

Entry 14
- Student: Teppei Onishi
- Artifact: app/services/cart_service.py, app/schemas/cart.py, app/api/routes/restaurants.py, app/services/restaurant_services.py, tests/Test_cart.py, tests/test_resturaunts.py
- Label: AI-Generated
- AI tool: GPT-6.2-Sol
- Purpose: Used it to mass replace function signatures and call sites with UUIDs. Also wrote a temporary script to fix test data.
- Influence: Repetitive simple work that requires you to find every place where an integer ID was used before, and convert it to use UUIDs.
- Validation: Page runs as expected, manually reviewed all changes, tests passed.
- PR: #199

Entry 15
- Student: Teppei Onishi
- Artifact: tests\test_customer_account_routes
- Label: AI-Assisted
- AI tool: GPT-6.2-Sol
- Purpose: Used it to suggest authentication cases tests should cover.
- Influence: Suggested the cases to cover.
- Validation: Ran the full pytest suite and it passed.
- PR: #206

Entry 16
- Student: Teppei Onishi
- Artifact: app/services/cart_service.py
- Label: AI-Assisted
- AI tool: GPT-6.2-Sol
- Purpose: Used it to guide me in the right direction to solve bug
- Influence: Little hints as to what was needed.
- Validation: Full run through of page to make sure cart restauarant_id would reset.
- PR: #178

Entry 17
- Student: Teppei Onishi
- Artifact: app/api/routes/restaurants.py, app/repositories/restaurant_repository.py, app/services/restaurant_services.py, tests/test_resturaunts.py
- Label: AI-Assisted
- AI tool: GPT-6.2-Sol
- Purpose: Used it to guide improvements to restaurant error handling across the API, service, and repository layers.
- Influence: Suggested how to handle missing restaurants and menu items and return clear 404 responses.
- Validation: Updated tests to check how the repository and service handle missing restaurants and menu items.
- PR: #197

Entry 17
- Student(s): Vassilios Simeonidis
- Artifact: repo layer:cart_repo, order_repo, order_repo, api layer:cart, order_routes, checkout_routes, service:cart_service, order_service
- Label: AI-REVISED
- AI tool: chatgpt
- Purpose: wrote sudo code and functions, then chat turned those into python
- Influence: ai assisted in creating the final product from a human base and then used to 
- Validation: tests running with no issues, and code was double checked by me thoroughly. the other member also checked my code 
- PR: both epics done by me

Entry 17
- Student(s): Vassilios Simeonidis
- Artifact: app/tests(most files were touched)
- Label: AI-Assisten
- AI tool: chatgpt
- Purpose: to refactor the style and whitespaces of the tests. new test were written by me, and it suggested some overlapping tests
- Influence: ai just did formatting 
- Validation: ai did not write the code
- PR: #197

Entry 19
- Student: Teppei Onishi
- Artifact: app/schemas/order.py, app/services/order_service.py, tests/test_orders.py, tests/test_order_history_integrity.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to save restaurant name and delivery address on orders at checkout, and create tests that check that past orders stay unchanged when data is changed later.
- Influence: Gave code on order fields, checkout change, and tests to cover renamed or deleted restaurants, changed addresses, changed menu items, and old orders missing the saved fields.
- Validation: Ran full test suite and everything passed. 
- PR: #247

Entry 20
- Student: Teppei Onishi
- Artifact: frontEnd/order-details.html, frontEnd/order-details.js, frontEnd/order-history.js
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to show the restaurant name and delivery address saved on each order on the order history and order details pages.
- Influence: Gave code to show the saved name and address, falling back to the current restaurant name and "Not recorded" for old orders without them.
- Validation: Tested the pages in the browser with the API docs
- PR: #248

Entry 21
- Student: Teppei Onishi
- Artifact: app/repositories/order_repo.py, tests/test_orders.py, tests/test_order_history_integrity.py, tests/tests_multiple_sub_tests.py, tests/test_order_storage.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to split orders into current and completed files, making sure that all fixtures connect properly. Also for writing tests that check that an order is never lost when moving between files. 
- Influence: Gave code for reading both files, update_order, text fixture changes, and its own tests. 
- Validation: Ran the full test suite and everything passed.
- PR: #249


Entry 22
- Student(s): Vassilios Simeonidis
- Artifact: app/tests, app/frontend/, app/api
- Label: AI-REVISED
- AI tool: chatgpt
- Purpose: many test files and frontend files required minor changes. ai worked as a catch-all
- Influence: ai just worked as a ctr-f for test and front end files.
- Validation: the tests and functions were mostly unchanged. i checked the changes, and made sure it only changed the endpoint names
                i als tested to make sure al frontend had remained functional.
                api - just slightly modified some endpoints to include security. 
- PR: #252


Entry 23
- Student(s): Vassilios Simeonidis
- Artifact: app/security, app/tokens/ app/sercives/suth_service
- Label: AI-assisted
- AI tool: chatgpt
- Purpose: assisting in understanding of front end authentication. other code was taken from tutorial.
- Influence: ai layed out how to change multiple functions
- Validation: double checked against tutorials from open api on securty first steps. most code was taken from here and changed slightly. tutorial: https://fastapi.tiangolo.com/tutorial/security/
- PR: #252


Entry 24
- Student: Teppei Onishi
- Artifact: app/api/routes/report_routes.py, app/services/report_service.py, app/schemas/report.py, app/main.py, tests/test_reports.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to add revenue by restaurant and most-ordered menu item reports, and to fix the most-ordered report so it only counts received orders.
- Influence: Gave code for the two report endpoints, the fix to skip orders that aren't received, the role check, and the tests for them.
- Validation: Ran the full test suite, including tests for received-only counting, sorting, ties, empty results, sign-in and role access.
- PR: #254


Entry 25
- Student: Teppei Onishi
- Artifact: frontEnd/reports.html, frontEnd/reports.js, frontEnd/restaurant.html
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to add a reports page showing revenue by restaurant and most-ordered menu items, reachable from the restaurant side.
- Influence: Gave code for loading both reports into tables, the empty and error messages, shared ranks for tied items, and the sign-in redirect.
- Validation: Tested the page in the browser with the sample data, empty data, the backend stopped, and signed out.
- PR: #255


Entry 26
- Student: Teppei Onishi
- Artifact: app/api/routes/report_routes.py, app/services/report_service.py, app/schemas/report.py, tests/test_reports.py
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan the order counts by status report and to review my code and tests.
- Influence: Gave example code for the report, route and tests, which I rewrote to match my other report functions.
- Validation: Ran the full test suite. 
- PR: #267

Entry 27
- Student: Teppei Onishi
- Artifact: frontEnd/shared/format.js, frontEnd/reports/reports.html, frontEnd/reports/reports.js, frontEnd/orders/order-history.html, frontEnd/orders/order-history.js, frontEnd/orders/order-details.html, frontEnd/orders/order-details.js
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan showing order counts by status on the reports page, and moving the status labels into one shared file instead of copying them.
- Influence: Gave example code for the shared format.js, the new reports section and row builder, and reviewed my changes.
- Validation: Checked in the browser that the reports page shows all five statuses with their counts, that order history and order details still show statuses, and that the section shows an error when the backend is stopped.
- PR: #272


Entry 28
- Student: Teppei Onishi
- Artifact: app/schemas/order.py, app/services/order_service.py, app/main.py, tests/test_order_status.py
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan the order status rules, so orders only move one step forward and invalid changes are rejected.
- Influence: Gave example code for the allowed transitions, the status change function, the 409 handler and the tests. It suggested taking the new status as input so a repeated request is rejected instead of moving the order twice.
- Validation: Ran the full test suite.
- PR: #277

-
 Entry 29
- Student: Teppei Onishi
- Artifact: app/services/restaurant_services.py, app/api/routes/restaurant_routes.py, frontEnd/restaurant/restaurant.html, frontEnd/restaurant/restaurant.js, tests/test_resturaunts.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to find out why adding menu items from the restaurant page did not work, and to fix it.
- Influence: Found that the add menu item form was never connected to the API, and that duplicate item names were allowed. Gave example code to connect the form, only list the signed-in account's restaurants, reject duplicate item names with 409, and a regression test for duplicates.
- Validation: Ran the full test suite after merging main, and tested adding items and a duplicate item in the browser with a restaurant account.
- PR: #283

Entry 30
- Student: Rayan Cooper
- Artifact: app\api\routes\report_routes.py, app\services\delivery_service.py
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to overlook and ensure that all files with small relations would be updated
- Influence: Adjusted small comments in the ReadMe and report_routes.py to ensure they were updated
- Validation: Ensured comments were correctly adjusted
- PR: #278

Entry 31
- Student(s): Vassilios Simeonidis
- Artifact: order_repo
- Label: AI-generated
- AI tool: chatgpt
- Purpose: generated comments for 
- Influence: ai wrote the comments underneath each function
- Validation: i look at them, and edited slightly for each
- PR: #286


Entry 32
- Student: Teppei Onishi
- Artifact: app/services/restaurant_services.py, frontEnd/restaurant/restaurant.html, frontEnd/restaurant/restaurant.js, tests/test_resturaunts.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and connect the Edit Menu Item button on the restaurant page, which was not connected to the API.
- Influence: Gave example code for an item dropdown that fills in the form, the edit request, keeping the chosen restaurant after a reload, rejecting a rename to a name already on the menu with 409, and tests for it.
- Validation: Ran the full test suite, and tested editing an item's name, price and description in the browser with a restaurant account.
- PR: #290

Entry 33
- Student: Rayan Cooper
- Artifact: tests\test_delivery_storage.py, tests\test_delivery_service.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Requested for it to generate suitable tests and check over all the code modified/created as extra security measure
- Validation: Ran all tests to ensure passing, read over each and ensured they did as required, alongside prompting Claude for a
  a second run to ensure to errors exist.
- PR: #279

Entry 34
- Student: Rayan Cooper
- Artifact: tests/test_order_status_routes.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Requested for it to generate suitable tests and check over all the code modified/created as extra security measure
- Validation: Ran all tests to ensure passing, read over each and ensured they did as required, alongside prompting Claude for a
  a second run to ensure to errors exist.
- PR: #294

Entry 35
- Student: Teppei Onishi
- Artifact: frontEnd/restaurant/restaurant.html, frontEnd/restaurant/restaurant.js
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and connect the Edit Restaurant button on the restaurant page, which was not connected to the API.
- Influence: Gave example code for a restaurant dropdown that reuses the existing options, filling in the name and cuisine when one is chosen, and the edit request.
- Validation: Tested editing a restaurant's name and cuisine in the browser with a restaurant account.
- PR: #291


Entry 36
- Student: Teppei Onishi
- Artifact: app/api/routes/restaurant_routes.py, frontEnd/restaurant/restaurant.js, tests/test_resturaunts.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and connect the Delete Restaurant and Delete Menu Item buttons on the restaurant page, which had no backend routes and were not connected.
- Influence: Found that the delete functions existed in the service and repository but had no API routes. Gave example code for the two documented DELETE routes with owner checks, the tests, and the frontend buttons with a confirm prompt. It also checked how carts and orders are affected by a delete, and placed the code to avoid conflicts with the error handling PR.
- Validation: Ran the full test suite, and tested deleting items and restaurants in the browser with a restaurant account, including cancelling the confirm prompt.
- PR: #298


Entry 37
- Student: Teppei Onishi
- Artifact: app/services/restaurant_services.py, app/api/routes/restaurant_routes.py, frontEnd/restaurant/restaurant.js, tests/test_resturaunts.py, tests/test_restaurant_ownership.py
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan how to allow only one restaurant per account, and to find why two tests failed after my changes.
- Influence: Gave example code for the check in create_restaurant that returns 409, the route documentation, the frontend error message, and the tests.
- Validation: Ran the full test suite, checked /docs, and tested creating a first and second restaurant in the browser with a restaurant account.
- PR: #299


Entry 38
- Student: Teppei Onishi
- Artifact: app/services/order_service.py, app/api/routes/order_routes.py, tests/test_order_status_routes.py, docs/README.md
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan US 6.2 Task 3 against what was already merged, add an endpoint that lists orders for the signed-in owner's restaurants.
- Influence: (your full original text)
- Validation: Ran the full test suite.
- PR: #301


Entry 39
- Student: Rayan Cooper
- Artifact: tests\test_delivery_progress.py, tests\test_delivery_end_to_end.py, tests\test_delivery_routes.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Requested for it to generate suitable tests and check over all the code modified/created as extra security measure
- Validation: Ran all tests to ensure passing, read over each and ensured they did as required, alongside prompting Claude for a
  a second run to ensure to errors exist.
- PR: #302


Entry 40
- Student: Teppei Onishi
- Artifact: frontEnd/orders/order-management.html, frontEnd/orders/order-management.js, frontEnd/restaurant/restaurant.html, docs/README.md
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and build a page where restaurant owners see their orders and move each one to its next status.
- Influence: Gave example code for the page using the GET /order/restaurant and PATCH /order/{order_id}/status endpoints, showing only the next status button, showed API errors and reloaded the list after a change, and sent signed-out users to the login page.
- Validation: Tested in the browser with a restaurant account and a customer account.
- PR: #303

Entry 41
- Student(s): Vassilios Simeonidis
- Artifact: tests/test_reports.py. 
- Label: AI-REVISED
- AI tool: chatgpt
- Purpose: changed the endpoint names in the testing files, as well as some function input outputs
- Influence: ai only changed some locations and inputs
- Validation: double checked tests, and double checked that they matched
- PR: #314

Entry 42
- Student: Teppei Onishi
- Artifact: app/schemas/order.py, app/schemas/delivery.py, app/services/order_service.py, tests/test_order_cancel.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to update the task list to match the merged delivery work, then plan and build the cancel rule in the order service.
- Influence: Checks that a delivery and its order always match, so cancelling an order mid-delivery would leave the delivery stuck. Suggested a cancelled delivery status that counts as finished, and gave example code for the cancellable statuses, cancel_order, and the service tests.
- Validation: Ran the full test suite.
- PR: #312


Entry 43
- Student: Teppei Onishi
- Artifact: app/api/routes/order_routes.py, tests/test_order_status_routes.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and build the cancel order endpoint, so signed-in customers can cancel their own orders through the API.
- Influence: Suggested the /order/me/orders/{order_id}/cancel route with the customer taken from the token, since the other customer order routes are not secured yet, and gave example code for the route and its API tests.
- Validation: Ran the full test suite. 
- PR: #313


Entry 43
- Student: Teppei Onishi
- Artifact: frontEnd/orders/order-details.html, frontEnd/orders/order-details.js
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to plan and build the cancel button on the order details page, so customers can cancel an eligible order from the frontend.
- Influence: Gave example code for a Cancel Order button that only shows for cancellable statuses (one list in the page matching the backend's cancellable statuses), asks the customer to confirm, and reloads the order so the new status and the button stay correct.
- Validation: Tested in the browser as a customer.
- PR: #315


Entry 44
- Student: Rayan Cooper
- Artifact: tests\test_checkout.py, docs\README.md
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: Used to write appropriate tests, alongside formatting and correcting what was added to the README.
- Influence: Wrote certain tests and corrected errors I'd made in certain parts. I verified that the README was correct and no
  major changes were issued that required adjusting.
- Validation: Read over the modified tests and understood where I'd gone wrong, as well as checking the AI's tests
- PR: #318

Entry 45
- Student: Rayan Cooper
- Artifact: tests\test_order_creation.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Requested for it to generate suitable tests and check over all the code modified/created as extra security measure
- Validation: Ran all tests to ensure passing, read over each and ensured they did as required, alongside prompting Claude for a
  a second run to ensure to errors exist.
- PR: #319

Entry 46
- Student: Rayan Cooper
- Artifact: frontEnd\driver\driver.html, frontEnd\driver\driver.js, tests\conftest.py, tests\test_driver_flow.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Requested for it to generate suitable tests and check over all the code modified/created as extra security measure
- Validation: Ran all tests to ensure passing, read over each and ensured they did as required, alongside prompting Claude for a
  a second run to ensure to errors exist.
- PR: #325

Entry 47
- Student: Rayan Cooper
- Artifact: frontEnd\shared\format.js, frontEnd\orders\order-management.js, frontEnd\orders\order-history.js, 
  frontEnd\orders\order-details.js, frontEnd\orders\order-details.html, frontEnd\driver\driver.js, frontEnd\driver\driver.html
- Label: AI-Assisted
- AI tool: Claude Opus 5.5
- Purpose: To create the front end in HTML and JavaScript in a well ordered and sorted method. Made multiple changes based on how
  the end result should look/come out
- Validation: Went through the front and back end to ensure that everything works as expected and required. Signed in through multiple accounts and created some to ensure safety.
- PR: #325

Entry 48
- Student: Teppei Onishi
- Artifact: tests/test_unavailable_item.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to check the M3 testing requirements against the existing tests, find what was missing for the unavailable menu item, and write integration tests for it.
- Influence: Gave example code for tests, covering placing an order with an unavailable item, a cart with one unavailable item, and an item made unavailable after it was added to the cart.
- Validation: Ran the new tests and the full test suite.
- PR: #325


Entry 49
- Student: Teppei Onishi
- Artifact: app/main.py, app/api/routes/order_routes.py, tests/test_order_creation.py
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to check the M3 persistence failure requirements against the existing tests, and add what was missing so a failed order save is tested through the API.
- Influence: Gave example code for an error handler that returns a JSON 500 when a data file cannot be saved, documented the 500 on the create order endpoint, and gave a test that makes the order save and the cart clear fail and checks the error, that no order is saved or shown in history, and that the cart is unchanged.
- Validation: Ran the new test and the full test suite.
- PR: #327


Entry 50
- Student: Teppei Onishi
- Artifact: tests/test_multiple_sub_tests.py (renamed from tests/tests_multiple_sub_tests.py)
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to check why the multi-step workflow tests, including the regression test that never ran, and to update them so pytest runs them and they pass.
- Influence: Found that pytest never collected the file because its name started with "tests_", and that all four tests failed when run because they used removed routes, the old order_repo.filep, and restaurant ids that did not exist. Gave example code that combines the fixtures into one that points every repository at temp files including the split order files, uses the current routes with a separate restaurant owner account.
- Validation: Ran the four tests and the full test suite.
- PR: #328


Entry 51
- Student: vassilios simeonidis
- Artifact: restaurant_services.py, restaurant_routes.py
- Label: AI-assited
- AI tool: chatgpt
- Purpose: move code over from api layer to service
- Influence: ai did not write code, it just moved existing code into service
- Validation: manual double check for each function.
- PR:#330


Entry 52
- Student: Teppei Onishi
- Artifact: frontEnd/shared/api.js, frontEnd/shared/app.js, frontEnd/customer/customer.js, frontEnd/restaurant/restaurant.js, frontEnd/driver/driver.js
- Label: AI-Generated
- AI tool: Claude Opus 5.5
- Purpose: Used it to find why the customer and restaurant pages opened from the index without signing in while the driver page asked for login, to fix the console errors on the index page, and to check that the changes did not affect the authentication and authorization rules.
- Influence: Found that the restaurant page had no sign-in check and the customer page sent signed-out users back to the index instead of to login. Gave example code for a shared requireRole check in api.js used by the customer, restaurant and driver pages, which goes to the login page when signed out or the session has expired and to the account's own page for the wrong role. Found that the old restaurant manager code in shared/app.js used elements the index page does not have and caused both console errors, and gave the lines to remove. Checked the backend role checks to confirm the frontend check matches them and that they are unchanged.
- Validation: Reviewed the diff with Claude, and checked in the browser that each page goes to the login page when signed out, goes to the account's own page when signed in with another role, and loads normally with the right role. Checked that the index page shows the restaurant list with no console errors. Backend tests are unchanged and still pass.
- PR: #331
