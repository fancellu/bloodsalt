# files: disk, URIs and the web

The [engine](SALT.md) only knows URIs and asks its program for the bytes. `files/` is what the two programs share to answer
that. A path is a `str`, and a URI a `salt.SourceUri` or `salt.DestinationUri`, so they cannot be mixed up. It is a library because a Blood program cannot depend on another program. It depends on `salt` for errors and
encodings.

| Function | What it does |
| --- | --- |
| `files.source(path)`, `files.destination(path)` | the `file:` URI of an absolute path, to read or to write, with `%20` for a space and so on |
| `files.from_uri(uri)` | the path of a `file:` URI, or nothing |
| `files.read(uri)` | the bytes of a file |
| `files.write(uri, bytes)` | writes a file, and makes the folders that are missing |
| `files.collection(uri)` | the files in a directory, sorted: `file:///data?select=*.xml` |
| `files.is_remote(uri)` | is this file on another computer? |
| `files.is_web(uri)` | is this `http:` or `https:`? |
| `files.web_get(uri)` | what a web server gives |

Failures are `salt.Err` with the code `FODC0002`, or `XTDE1460` and `SENR0001` for writing, apart from bytes that do not fit their encoding.

## Files

* Paths may have `\` or `/`. Windows drives are `file:///C:/..`, and shares are `file:////host/share/..`.
* `is_remote` exists because opening a file on a share makes Windows tell that computer who the user is. The command line
  program asks it first ([when shares are allowed](CLI.md#files-on-other-computers)).
* `collection` takes the names that fit `select` (`*` and `?`). It does not go into folders below.

## The web

`web_get` runs `curl`, which has to be installed. Blood has a TLS package of its own, but that has not been audited yet.

* Only `http` and `https`, also after a redirect. At most 10 redirects, 60 seconds and 200 MB.
* A `.curlrc` changes nothing.
* The `charset` that the server names counts more than what a text says about itself, as the specifications want. The text
  comes back as UTF-8 with a byte order mark. A `charset` that we do not know is ignored. Bytes that do not fit one that we
  know are the error `FOUT1190`.

Nothing here asks whether reading from the web is allowed: that is up to the program.
