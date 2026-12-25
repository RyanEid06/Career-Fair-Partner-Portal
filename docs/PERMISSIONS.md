# Permission matrix

| Operation | Anonymous | Invited and verified company | Authorized staff |
| --- | --- | --- | --- |
| Sign-in and verification endpoints | Yes; mode and rate limited | Yes | Yes |
| Published fair map and protected photos | No | Yes, no other company identity | Yes |
| Draft fair/map preview | No | No | Yes |
| Request an open or pending booth | No | Yes; own company only | No; use direct reservation |
| Read booking details | No | Own company only | All |
| Approve, decline or reserve | No | No | Yes |
| Edit fairs, booths, geometry and photos | No | No | Yes |
| Manage companies and partner invitation access | No | No | Yes |
| Audit and aggregate management counts | No | No | Yes |

Django/DRF enforce policy independently of Vite. Partner ownership and activity are derived from the verified server session and current database membership, never a caller-provided company ID. Company deactivation and partner revocation take effect on the next protected request and invalidate older sessions. Role grants for Entra administrators require the configured stable object ID in the intended tenant; partner invitation does not grant staff access.
