# Campus reference floor plan

This original schematic uses the user-provided campus picture for the building relationships and the final verbal directions for the event arrangement. The [USEK main campus plan](https://www.usek.edu.lb/Content/Assets/20251110UniversityCatalog2526-032446.pdf#page=20) and [Career Office campus illustration](https://www.usek.edu.lb/Content/Assets/20181121CareerPlan-123323.pdf#page=5) provide background. This is a booking plan, not a survey, walking-time map, accessibility approval or fire clearance drawing.

| Fair area | Booths | Arrangement |
| --- | ---: | --- |
| D forecourt | 9 | Three across the top and three more down each side, with the bottom open. |
| C lawn | 12 | Two rows of six along the long sides. |
| West square | 5 | Three on the right, one at the top left and one at the bottom left. The pedestrian route runs between them. |

The two paved squares share the same top and bottom edges. Block A is shorter, up and to the left. White paths touch edge-to-edge. The gate path meets the western end of the D–C intersection and runs through the west square, where it meets the west junction between the two left booths. The lawn below Block A is decorative and takes no booths. The editor and API reject booth footprints overlapping either path. The theater and cafeteria are intentionally omitted. Booth colors keep their meaning: Available, Pending, and Booked. Exact geometry and measured clearances remain to be confirmed on site.

**Fresh demo:** the starter floor plan has 26 available booths, no event date, and no preloaded companies, invitations or bookings.

**Existing demo:** the seed does not move booths, rewrite bookings, or reset administrator credentials. To add this version beside the original fair or an earlier campus draft, start the updated software with the existing project database, then run:

```powershell
docker compose exec backend python manage.py seed_demo --reference-copy
```

This creates a separate unpublished “Clean Campus Layout” fair without sample bookings. Open **Map editor**, switch to the new draft, review, then publish explicitly if appropriate. For a native installation, run the same management command with the local pilot environment and Python virtual environment. Do not reset the database.
