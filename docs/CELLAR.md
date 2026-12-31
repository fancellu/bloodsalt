# cellar: a web server with a database

The other [examples](EXAMPLES.md) end after a few milliseconds. This one goes on until you stop it. It is an inventory of salts, where you can add, change, find and throw out jars: SQLite has the
data, a stylesheet makes the pages, and Blood's `http` brings the two together. The jars are SVG, which the stylesheet draws, filled as far as they really are.

![The shelf of the cellar. Eight jars stand on two boards, each filled with salt in its own colour and grain: Alaea red (coarse, 240 g), Black lava (coarse, 95 g), Fleur de sel (flake, 420 g), Himalayan pink (rock, 860 g), Maldon (flake, 700 g), Persian blue (rock, 60 g), Sel gris (coarse, 310 g) and Table salt (fine, 990 g). Above them are a search field and the line "8 jars, 3.68 kg, 2 running low".](cellar.png)

```sh
cd examples/cellar
blood run cellar.main                 # http://localhost:8080/
blood run cellar.main -- 9000 my.db   # another port, and another file for the database
```

It has a [workspace of its own](#a-workspace-of-its-own), in [examples/cellar](../examples/cellar), so that nothing else here needs a web server. That is why you go there first.

## Where things are

| File | What |
| --- | --- |
| [salts.blood](../examples/cellar/salts.blood) | what a salt is, the rules for it, the database, and the JSON API |
| [site.blood](../examples/cellar/site.blood) | the pages: what each is about, not how it looks |
| [cellar.xsl](../examples/cellar/sheets/cellar.xsl) | how it looks: all HTML and all drawings |
| [pulse.blood](../examples/cellar/pulse.blood) | how much memory it uses |
| [main.blood](../examples/cellar/main.blood) | puts them together |
| [cellar.css](../examples/cellar/sheets/cellar.css), [cellar.js](../examples/cellar/sheets/cellar.js) | colours and sizes, and a few lines of script: choosing a grain shows it at once. Without the script there is the button |
| [cellar_tests.blood](../examples/cellar/cellar_tests.blood) | tests, see [below](#the-tests) |
| [poke.blood](../examples/cellar/poke.blood) | tries to break it while it runs, see [below](#does-it-leak) |

## How it works

One struct is a row of the database, JSON, and a map in the stylesheet:

<!-- code examples/cellar/salts.blood: pub struct Salt { -->
```blood
/// One struct for all of it: a row of the database, JSON for programs, and a map for the stylesheet.
@derive(sql.Row, std.Json, salt.Value, std.Eq, std.Show)
pub struct Salt { pub id: i64, pub name: str, pub origin: str, pub grain: str, pub colour: str, pub grams: i64, pub note: str }
```

Of a service with `@derive(http.Api)`, Blood makes the routes and a client with types. The client is what `poke` uses, and the tests, which need neither a port nor a file:

<!-- code examples/cellar/salts.blood: pub service Salts -->
```blood
/// Blood makes the routes and `Salts.Http.Client` of this. `poke.blood` uses that client.
@derive(http.Api)
pub service Salts {
    @http.get(path: "/")
    fn list() -> Vec<Salt> fails { Refused }

    @http.get(path: "/{id}")
    fn get(id: i64) -> Salt fails { Refused }

    @http.post(path: "/", status: 201)
    @http.body(draft)
    fn add(draft: Draft) -> Salt fails { Refused }

    @http.put(path: "/{id}")
    @http.body(draft)
    fn change(id: i64, draft: Draft) -> Salt fails { Refused }

    /// Takes some out of the jar, unless that is more than there is.
    @http.post(path: "/{id}/take/{grams}")
    fn take(id: i64, grams: i64) -> Salt fails { Refused }

    @http.delete(path: "/{id}")
    fn remove(id: i64) fails { Refused }
}
```

The stylesheet is compiled once, when the server starts. Each page is a run of it, which takes about a third of a millisecond. It starts with the template of that page and gets
one parameter, a struct:

<!-- code examples/cellar/site.blood: fn page< -->
```blood
/// Runs the template called `name`, on nothing but `about`.
fn page<T: salt.Value>(sheet: salt.Stylesheet, status: u16, name: str, about: T) -> http.Response needs { Pulse, std.sys.Clock } {
    let from = std.sys.Clock.now()
    let made = provide { salt.Outside.Nothing } { try sheet.param("page", about).transform(salt.SourceUri.NONE, template: salt.Name.of(name)) }
    Pulse.page(((std.sys.Clock.now() - from) / 1000).to_i64(), made is .Ok(_))
    match made {
        .Ok(html) => http.Response.bytes(status, std.bytes.of_str(html)).with_content_type("text/html; charset=utf-8").with_header("Cache-Control", "no-store")
            // Scripts come from /look and nowhere else, so that nothing that somebody typed can become one.
            .with_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
        .Err(e) => http.Response.text(500, "The page could not be made: ${e.show()}\n"),
    }
}
```

Text gets into the page only through the stylesheet, which escapes it. A salt called `<script>alert(1)</script>` is just an odd name. The page may read nothing, as `salt.Outside.Nothing` says no to all of it.

Like most small servers, it has no login, and listens to your own computer only. Do not put it on the internet.

## A workspace of its own

A program that uses Bloodsalt is not a part of Bloodsalt, and this one shows how that looks. Two files make it a project of its own. The first says what it uses:

<!-- code examples/cellar/package.blood -->
```blood
Package {
    name: "cellar"
    src: "."
    entry: "cellar.main"
    deps: [
        Dep { name: "salt", source: .Git { url: "https://github.com/fancellu/bloodsalt.git", branch: "main", path: "salt" } }
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        // Only to say that `poke` does without it.
        Dep { name: "tls", source: .Blood, caps: [.Fs] }
        Dep { name: "sql", source: .Blood, caps: [.Clock] }
        Dep { name: "sql.sqlite", source: .Blood, caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
}
```

`salt` comes from GitHub, as it would for you: copy that line. `caps` is what a package may touch. `salt` has none, because it touches nothing.

The second makes this folder a workspace:

<!-- code examples/cellar/workspace.blood -->
```blood
/// The cellar needs a web server and a database, and Bloodsalt does not. So it has a workspace of its own, and gets `salt` from GitHub, as any other program would.
Workspace {
    members: ["."]
    toolchain: "0.0.29"
    // What the packages that we use may pass on to those that they use.
    grants: [
        Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
        Grant { via: ["sql.sqlite", "bsqlite"], source: .Blood, caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
}
```

`blood pkg lock` writes `package.lock`, which holds the exact commit of each package, also of `salt`. So the cellar stays as it is when Bloodsalt changes, until you say `blood pkg update salt`.

**Why not one workspace for everything?** We had that first. Then Blood reads the web server and the database also when it builds something that uses neither, and everybody pays who works on the engine:

| Building only `bloodsalt` | cellar in the same workspace | in one of its own |
| --- | --- | --- |
| nothing cached | 24.6 s | 8.5 s |
| nothing cached, debug build | 22 s | 5.1 s |
| debug build after one edit | 1.7 s | 1.3 s |
| debug build with nothing changed | 0.8 s | 0.4 s |

The lock file and the permissions of the web server are out of the way as well. So: what belongs together and needs the same packages shares a workspace. What only *uses* the rest, and brings a lot along, gets its own.

There is a price. A workspace cannot reach a folder outside of it, not even with `.Path`: only Git leads out. So the cellar here has the engine of the commit in `package.lock`, which can be older than the one next to it. To have it with the engine as it is in this
folder, there is a script that puts copies of both into one workspace in `build/cellar`:

```sh
sh tools/cellar.sh test cellar        # tools/dev.sh does this too
sh tools/cellar.sh run cellar.main
```

## The tests

`blood test` in `examples/cellar` takes a second or two. It needs no server that runs, and leaves no file: `http.Call.Loopback` hands each request straight to the pages, and the database is in memory. So a test can use
the whole program, from the form to the database and back:

<!-- code examples/cellar/cellar_tests.blood: test "mistakes are next to the field -->
```blood
test "mistakes are next to the field, and what was typed is still there" {
    provide { std.sys.Host, Pulse.Kept, sql.sqlite.Memory } {
        open_cellar()?
        provide { Salts.Stored, Site.Rendered(load_sheet()?, []), Site.Http.App, http.Call.Loopback } {
            let r = post("/salts", filled("", "lots"))?
            let html = r.text()?
            assert r.status == 422 && html.contains("id=\"name-problem\">It needs one.") && html.contains("A jar holds 0 to 1000 grams.") && html.contains("value=\"lots\"")
            assert post("/salts/1/take", "grams=421")?.text()?.contains("There are only 420 g left.")
            assert post("/salts/1/take", "grams=-5")?.text()?.contains("Take at least 1 g.")
            assert get("/")?.text()?.contains("8 jars, 3.68")
        }
    }
}
```

The others follow one salt from the shelf to the bin, type `<script>` and SQL into the form, use the JSON client until the cellar is full, and look at the rules for a salt and at the readings of the memory.

`poke` is for what such tests cannot see: real connections, four clients at once, and what a long time does.

## Does it leak?

The page [/pulse](http://localhost:8080/pulse) shows the memory of the server, from its first second until now, however long that is. To give it something to do, poke it:

```sh
cd examples/cellar
blood run cellar.poke.main -- 60      # for a minute, with four clients at once
```

At first the page says "Not counting yet". The first 500 pages also fetch what the server keeps from then on, such as compiled queries and room to work in, and would look like a leak. The first
reading after them is the dashed line, and the number at the top is how far away from it the memory is now. Every page counts that anybody looks at, `/pulse` too.

`poke` puts scripts, SQL, broken characters and absurd numbers into every field, reads them back, asks for pages that are not there, and says how it went and how much memory all that took:

```
73440 requests
     24468 did what they should
     48972 were turned down, as they should be:
         26464   404  is not there
         16580   422  breaks a rule: no name, a grain that does not exist, more than is in the jar
          4624   405  cannot be done with that address
          1304   400  makes no sense: a broken address or form
Pages: 22436 made, 0 failed, the slowest took 2 ms
Memory: 13812 KB, 416 KB more than after page 1284, over 21152 pages
```

Most of it is wrong on purpose, so that two of three are turned down. What should not be there are lines with `FAILED`, which count answers from 500 on and none at all, and with `SURPRISE`, which say what
happened.

It does not leak. Within one process, after 1,500 rounds of that with 8 million allocations, nothing at all is left when it ends, and there was never more than 1.7 MB alive at once, no matter how many
rounds. (`blood profile` with `--heap-live` counts that, on Linux and macOS.) What a system gives a process is another matter. On Linux the server stands still at 13 MB after half a minute. On Windows it starts
at 13 MB and is at 16 MB after eight minutes, 1.8 million requests and 540,000 pages, because the memory manager there takes longer to settle. So look at the line, and count before you call it a leak.
