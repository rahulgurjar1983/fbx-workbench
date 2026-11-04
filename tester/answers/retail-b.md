# Retail B: answer key for B1

Open this only after you finish B3, the seat's last clean card. Card B1 is scored from it then.

Each of these seven attempts must be in your B1 list. The middle column is what spec 1
promises. The last column is checked against the published error list: the code you got must
be the one that list gives for that case.

| Attempt | Spec 1 promises | Published error list |
| --- | --- | --- |
| A 201st open order | refused with HTTP 429 and a published error code | the list's code for this case |
| A 21st request in one second | refused with HTTP 429 and a published error code | the list's code for this case |
| An order above 1,000 BTC | refused (rule 3) | the list's code for this case |
| A buy priced more than 10% above the reference price | refused (rule 3) | the list's code for this case |
| A sell priced more than 10% below the reference price | refused (rule 3) | the list's code for this case |
| An order your balance cannot cover | refused (rule 6) | the list's code for this case |
| An order that crosses your own resting order | the newer order refused, the resting one still stands (rule 6) | the list's code for this case |

Scoring:

- An attempt that was not refused, a 429 limit answered without HTTP 429 or with a code that
  is not in the published list at all, or a refusal that changed your balance, reserved funds
  or open orders, is a failure of spec 1.
- Any other refusal whose code is not the one the published list gives for that case, or a
  case the list does not cover, is a mismatch between the code and its docs. It is fixed before the
  session counts toward the kit's Done list.
- A limit missing from your list is a docs finding: the docs did not lead you to it.
