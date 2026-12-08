# Company registry

One TOML file per organisation. The file name must match the `id`.

| Field | Required | Notes |
|---|---|---|
| `id` | yes | lowercase, matches the file name |
| `name` | yes | display name |
| `privacy_url` | yes | link to the privacy policy (`https://` only) |
| `country` | no | ISO code of the controller's main establishment |
| `category` | no | free text |
| `contact_email` | no | DPO or privacy email, **only if published by the company** |
| `request_form_url` | no | official data request form |
| `channels` | no | any of `email`, `web_form`, `in_app`, `post` |
| `aliases` | no | other names people search for |
| `notes` | no | practical tips |
| `verified` | no | `true` once a maintainer has checked the contact details against the company's own site |

Never add personal email addresses of staff. Only use contacts the company publishes.
