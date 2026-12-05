# AccessRequests

Snyk API reference for the AccessRequests endpoints, including request parameters and response schemas.

{% hint style="info" %}
This document uses the REST API. For more details, see the [Authentication for API](https://docs.snyk.io/developer-tools/snyk-api/authentication-for-api.md) page.
{% endhint %}

## Get access requests (Early Access)

`GET https://api.snyk.io/rest/self/access_requests`

| Field | Value |
| --- | --- |
| Method | `GET` |
| Path | `/self/access_requests` |
| Base URL | `https://api.snyk.io/rest` |
| Operation ID | `getAccessRequests` |
| Tag | `AccessRequests` |
| Response content type | `application/vnd.api+json` |
| Stability | Early Access (beta); reference API version `2023-12-21~beta` |
| Description | Get a list of the authenticated user's access requests. |

### Authentication

The endpoint uses the REST API. Authenticate with a Snyk API token or a bearer token:

- **APIToken**: `Authorization: Token <API_TOKEN>`. The API key value must be prefixed with `Token `.
- **BearerAuth**: `Authorization: Bearer <TOKEN>`.

The reference lists `APIToken` as the authorization scheme. A `401` response means the request is missing or has an invalid token; a `403` response means the token is valid but does not have the required permission (or has the wrong permission level).

### Request parameters

All parameters are query parameters.

| Name | Required | Type | Default | Constraints | Example |
| --- | --- | --- | --- | --- | --- |
| `version` | Yes | string | — | Must match the API version pattern: `YYYY-MM-DD`, optionally suffixed with `~wip`, `~work-in-progress`, `~experimental`, or `~beta`; or one of `wip`, `work-in-progress`, `experimental`, `beta`. | `2026-09-09` |
| `starting_after` | No | string | — | Opaque cursor returned by a previous request; starts the page immediately after the cursor. | `v1.eyJpZCI6IjEwMDAifQo=` |
| `ending_before` | No | string | — | Opaque cursor returned by a previous request; starts the page immediately before the cursor. | `v1.eyJpZCI6IjExMDAifQo=` |
| `limit` | No | integer (`int32`) | `10` | Minimum `10`; maximum `100`; must be a multiple of `10`. | `10` |
| `org_id` | No | array of UUID strings | — | One or more organization IDs to filter by. The parameter uses `style: form` with `explode: false`, so send them as a comma-separated list. | `<org-uuid>` |

The `version` pattern is:

```
^(wip|work-in-progress|experimental|beta|((([0-9]{4})-([0-1][0-9]))-((3[01])|(0[1-9])|([12][0-9]))(~(wip|work-in-progress|experimental|beta))?))$
```

The example uses `2026-09-09`; the endpoint's reference version is `2023-12-21~beta`. Use a version supported by your Snyk deployment. `version` is required; an invalid value produces `400`.

For multiple `org_id` values, the request looks like:

```
GET /rest/self/access_requests?version=2026-09-09&org_id=<uuid1>,<uuid2> HTTP/1.1
```

### Response

A successful request returns `200 OK` with `application/vnd.api+json`. The body is a JSON:API document with `data`, `jsonapi`, and `links`:

```json
{
  "data": [
    {
      "attributes": {
        "status": "pending"
      },
      "id": "59d6d97e-3106-4ebb-b608-352fad9c5b34",
      "type": "resource"
    }
  ],
  "jsonapi": {
    "version": "1.0"
  },
  "links": {
    "first": "example.com/api/resource",
    "last": "example.com/api/resource",
    "next": "example.com/api/resource",
    "prev": "example.com/api/resource",
    "related": "example.com/api/resource",
    "self": "example.com/api/resource"
  }
}
```

#### Body schema

The collection response is an object with these properties:

| Path | Required | Type | Description |
| --- | --- | --- | --- |
| `data` | Yes | array of `AccessRequest` | Access requests returned by the request. |
| `jsonapi` | Yes | `JsonApi` | JSON:API version information. |
| `links` | Yes | `Links` | Pagination and related links. |

**`AccessRequest`**

| Path | Required | Type | Description |
| --- | --- | --- | --- |
| `type` | Yes | string | Resource type. The example is `resource`; the pattern is `^[a-z][a-z0-9]*(_[a-z][a-z0-9]*)*$`. |
| `id` | Yes | string (UUID) | The Snyk ID of the access request. Example: `59d6d97e-3106-4ebb-b608-352fad9c5b34`. |
| `attributes` | Yes | `AccessRequestAttributes` | Attribute object. |

**`AccessRequestAttributes`**

| Path | Required | Type | Values |
| --- | --- | --- | --- |
| `status` | Yes | string | `pending` or `expired`. |

**`JsonApi`**

| Path | Required | Type | Values |
| --- | --- | --- | --- |
| `version` | Yes | string | JSON:API version; `1.0` in the example. Pattern: `^(0|[1-9]\d*)\.(0|[1-9]\d*)$`. |

**`Links`**

| Path | Type | Description |
| --- | --- | --- |
| `first` | `LinkProperty` | Link to the first page. |
| `last` | `LinkProperty` | Link to the last page. |
| `next` | `LinkProperty` | Link to the next page. |
| `prev` | `LinkProperty` | Link to the previous page. |
| `related` | `LinkProperty` | Link to a related resource. |
| `self` | `LinkProperty` | Link to the current request. |

`LinkProperty` is either:

- a URL string; or
- an object of the form `{"href": "<url>", "meta": { ... }}`, where `meta` is optional free-form metadata.

The `Links` schema allows these six properties and rejects additional properties. `data`, `jsonapi`, and `links` are required; the collection response also rejects additional top-level properties. `AccessRequest` and `AccessRequestAttributes` similarly reject additional properties.

#### Response headers

| Header | Type | Description |
| --- | --- | --- |
| `snyk-request-id` | string (UUID) | Unique ID for tracking the request. Include this when reporting an issue to Snyk. Example: `4b58e274-ec62-4fab-917b-1d2c48d6bdef`. |
| `snyk-version-requested` | string | The API version requested by the caller. |
| `snyk-version-served` | string | The API version the server resolved and served. |
| `snyk-version-lifecycle-stage` | string | Lifecycle stage: `wip`, `experimental`, `beta`, `ga`, `deprecated`, or `sunset`. |
| `deprecation` | string (date-time) | Deprecation date of the underlying endpoint; provided when the endpoint or version is deprecated. |
| `sunset` | string (date) | Sunset date; provided when the endpoint or version is being removed. |

### Pagination

- `limit` controls the page size. The default is `10`; allowed values are `10` through `100` in steps of `10`.
- Use `starting_after` to return the page of results immediately after an opaque cursor, or `ending_before` to return the page immediately before a cursor. The cursors are opaque; do not modify them.
- The response's `links` object provides `first`, `last`, `next`, `prev`, `related`, and `self` links. Each link is a URL string or an object with an `href` (and optional `meta`). If a link is absent, there is no corresponding page or relation.
- `org_id` filters by one or more organization IDs. Without `org_id`, the endpoint returns the authenticated user's access requests.

### Errors

Error responses use `application/vnd.api+json` and an `ErrorDocument`:

```json
{
  "jsonapi": {
    "version": "1.0"
  },
  "errors": [
    {
      "status": "403",
      "detail": "Permission denied for this resource"
    }
  ]
}
```

| Status | Description |
| --- | --- |
| `400` | Bad Request: A parameter provided as part of the request was invalid. |
| `401` | Unauthorized: The request requires an authentication token. |
| `403` | Forbidden: The request requires an authentication token with more or different permissions. |
| `404` | Not Found: The resource being operated on could not be found. |
| `500` | Internal Server Error: An error was encountered while attempting to process the request. |

An error item has these fields:

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `status` | Yes | string | HTTP status as a string; matches `^[45]\d\d$`. |
| `detail` | Yes | string | A human-readable explanation specific to this occurrence of the problem. |
| `code` | No | string | An application-specific error code. Example: `entity-not-found`. |
| `id` | No | string (UUID) | A unique identifier for this occurrence of the problem. |
| `source` | No | object | `pointer` (a JSON Pointer to the associated entity) and/or `parameter` (the query parameter that caused the error). |
| `links` | No | object | An `about` link to further details; the value is a URL string or an object with `href` and optional `meta`. |
| `meta` | No | object | Free-form metadata. |

The `errors` array contains at least one item. The `ErrorDocument` requires `jsonapi` and `errors` and rejects additional properties.

### Notes

- The endpoint is labeled **Early Access** in the reference; the OpenAPI document records beta stability. Behavior and schemas may change. Pin a supported `version` and validate responses in your integration.
- The reference version in the OpenAPI document is `2023-12-21~beta`; the example request uses a current date version (`2026-09-09`). Use the version supported by your Snyk API deployment.
- The API uses JSON:API. Send `Accept: application/vnd.api+json` and expect that media type in the response.
- Authentication requires a Snyk API token or bearer token with access to access requests. The API token header value must be prefixed with `Token `.

### Source

- [Snyk API reference: AccessRequests](https://docs.snyk.io/snyk-api/reference/accessrequests)
- [rest-spec.json](https://558411700-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FIEEjSXQQu36y0vmFV8zf%2Fuploads%2Fgit-blob-501dcdcf21fad1115ef49d8c95e366358c2e346c%2Frest-spec.json?alt=media)
- [Authentication for API](https://docs.snyk.io/developer-tools/snyk-api/authentication-for-api.md)
