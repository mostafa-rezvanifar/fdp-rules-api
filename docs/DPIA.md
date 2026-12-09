# Data protection note (DPIA screening)

Screening of the FDP Metadata Rules API and Checker against the questions of a data protection impact assessment (DPIA). Written by the developer as part of the project report; it is not legal advice. The Dutch supervisory authority (Autoriteit Persoonsgegevens) describes the full DPIA procedure; the formal decisions below (who is the controller, retention periods) must be confirmed by the project owner.

## 1. What the service does

| Item | Description |
|---|---|
| Purpose | Publish the metadata rules of the FAIR Data Point instruction manual and tell the author of a metadata record which fields break those rules. |
| Rules | Public information (60 rules from the manual). |
| Check | A user or an application sends one metadata record of one layer to `POST /api/v1/validate`. The service compares it with the rules and answers. |
| Stored by our code | Nothing. No database, no files, no accounts, no cookies, no analytics, no third-party scripts or fonts. |
| Hosting | Render (free plan), region Frankfurt (EU). The answers show that Cloudflare sits in front of it. A local copy can run in Docker on any computer. |

## 2. Data involved

| Data | Where | Personal data? |
|---|---|---|
| Rules and examples | `data/rules.json` | No (example address `mailme@example.com`). |
| Metadata record sent for checking | request body, held in memory while the answer is made | **Possibly.** Metadata can contain contact e-mail addresses, names of publishers or researchers, and free-text descriptions. Humanitarian projects may describe sensitive subjects. |
| Wrong values echoed back | answer of `/validate` (cut at 200 characters, only for wrong fields) | Same as above, returned only to the sender. |
| IP address and request line (method, path, status, time) | access logs of the hosting provider and its network; short-lived counter in memory for the request limit | **Yes** (IP address). The counter is not saved and is forgotten after one minute. Log retention is decided by the hosting provider. |
| Real FAIR Data Point metadata used in tests | structure and values copied from public pages of the EEPA FDP | Names of persons were replaced by placeholders. Only the public contact mailbox of the organisation (`HDS@eepa.be`) remains in the repository. |

The service never needs special categories of personal data. It only needs metadata, not the data the metadata describes.

## 3. Risks and what is already done

| Risk | Measure in place |
|---|---|
| Content of a record is kept or leaked | Nothing is stored; no logging of request bodies in our code; the page loads only its own files (strict content security policy). |
| Eavesdropping | HTTPS on the online service. |
| Misuse or overload | Request limit of 60 per minute per address; limits on size (20,000 characters per value, 100 fields). |
| Server used to reach other systems | The server never downloads an address it is given (the FDP reader script runs on the user's own computer). |
| Rules changed by outsiders | Rules are read-only through the API; changes only through the repository and tests (275 automated tests). |
| Container runs with too many rights | The Docker image runs as a normal user, not root. |

## 4. Assessment

- **Suitable:** checking metadata that is already public, or that contains no personal or sensitive information (the normal case: titles, versions, licenses, links, organisation contact points).
- **Not recommended on the public instance:** records whose free text contains personal or sensitive information about people.
- **For such records:** run the Docker copy on your own computer. Then the data never leaves it (`docs/INSTALL.md`).

## 5. Readiness (MoSCoW)

| Priority | Item | Status |
|---|---|---|
| Must | No storage of submitted metadata | Done |
| Must | HTTPS, request limit, size limits, no third-party content | Done |
| Must | State clearly on the page that nothing is stored | Done ("Nothing you type here is stored") |
| Should | Confirm who operates the public instance (controller) and the log retention period of the provider | Open: project owner |
| Should | Remove real persons' names from the test data (use placeholders) | Done |
| Should | Add a sentence to the page: do not enter personal or sensitive information | Open: small change |
| Could | Host the service on infrastructure of the organisation that owns the project | Open: after pilot |
| Won't | User accounts, stored history, analytics | Not planned |

## 6. Conclusion

The service is a stateless checker of public rules and does not store the metadata it checks. For metadata that is public or free of personal data it is ready to use. Before it is used for other projects, close the "Should" items above and keep sensitive records on a local copy.
