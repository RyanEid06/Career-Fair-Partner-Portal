# User guide

## As the Career Office
1. Open the local portal, select the administrator sign-in and use the generated demo credentials.
2. From Partners & access, create a fictional company if needed. Invite an approved `.test` address. The development mailbox receives the invitation immediately if using the file transport.
3. Open **Bookings**. Approve or decline a pending request with a reason, or reserve a booth directly for a company. The booth becomes Booked once a reservation is confirmed.
4. Use the map editor to select/add a booth and edit its code, dimensions, description and geometry. Drag or use the numeric geometry controls. Save to persist. Manage photos for the selected booth. Confirmed booth code and geometry cannot be moved, and booths with history cannot be deleted.
5. Filter Audit trail by action/resource when a decision or access event needs review. For a finished event, unpublish its fair rather than removing its history.

## As a company partner
1. Open the verification link from the invitation or use the approved email to request another sign-in link. For local demonstrations, open the test mailbox from the login page.
2. Open a published fair. Choose **2D map** for the top-down layout or **3D view** for an angled view of the same booths. Zoom in and use the arrow keys or drag the ground to pan. Select a booth with touch, mouse, Space, Enter, or the booth picker. The legend, picker and details show availability in words.
3. Request an Available or Pending booth. Pending means your company may compete with another request. Booked booths are unavailable. The first confirmed request wins; remaining pending requests are declined with a neutral explanation.
4. Open **My requests** for your company's latest status, notes and decisions.

## Manual walkthrough

Start with the seeded fair and use separate browser profiles for each signer. Create two fictional companies, for example Northstar Analytics and Cedarline Robotics. Invite `northstar@career-demo.test` and `cedarline@career-demo.test`, and read each link from the local test mailbox in its partner profile. In both partner sessions, request the same booth in either map view. Approve one request from **Bookings**. Refresh the partner sessions to see the confirmed and declined decisions and the Booked map status. Under **Audit trail**, check the approval and automatic decline. The automated PostgreSQL and browser tests also attempt and verify a blocked second reservation.

The [campus-reference schematic](CAMPUS_REFERENCE.md) is not a survey. Confirm boundaries and dimensions and obtain photo rights before using the pilot with real participants.
