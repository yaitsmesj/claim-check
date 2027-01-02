KNOWN = {"httponly", "secure", "samesite", "samesite=lax", "samesite=strict", "samesite=none"}


def read_cookie(line, login_path):
    """Read a Set-Cookie line as a browser does: capitals don't matter, and the last of two equal attributes counts."""
    pair, *rest = line.split(";")
    name, _, value = pair.partition("=")
    found = {}
    for part in rest:
        key, _, setting = part.partition("=")
        found[key.strip().lower()] = setting.strip().lower()
    path = found.get("path", "")
    if not path.startswith("/"):
        path = login_path.split("?")[0].rpartition("/")[0] or "/"
    return (name.strip(), found.get("domain", ""), path), value.strip(), found


def has(found, wanted):
    name, _, setting = wanted.lower().partition("=")
    if name != "samesite":
        return name in found
    return found.get(name) in ([setting] if setting else ["lax", "strict"])


def check(ctx, site, form, private_path, login_path, attributes):
    unknown = [a for a in attributes if not isinstance(a, str) or a.lower() not in KNOWN]
    if unknown or not attributes:
        ctx.cannot_run(f"attributes must list HttpOnly, Secure or SameSite, not {unknown or 'nothing'}")

    def opens(cookies):
        text = "; ".join(f"{key[0]}={value}" for key, (value, _) in cookies.items())
        return site.call(private_path, headers={"Cookie": text} if text else {}).value["status"] == 200

    if opens({}):
        ctx.cannot_run(f"{private_path} opens without signing in, so it can't show which cookie holds the session")
    answer = site.call(login_path, form=form).value
    cookies = {}
    for line in answer["cookies"]:
        key, value, found = read_cookie(line, login_path)
        cookies[key] = value, found  # a browser keeps the last one too
    if not cookies or not opens(cookies):
        ctx.cannot_run(f"the form sent to {login_path} got status {answer['status']} and {len(cookies)} cookies, "
                       f"and these don't open {private_path}")

    # Only cookies that matter for the session. Others, such as one against forged forms, may be meant for scripts.
    holding = [key for key in cookies
               if opens({key: cookies[key]}) or not opens({k: v for k, v in cookies.items() if k != key})]
    if not holding or not opens(cookies):
        ctx.cannot_run(f"can't tell which cookie holds the session: {private_path} answers differently each time")
    for key in holding:
        for wanted in attributes:
            ctx.case()
            if not has(cookies[key][1], wanted):
                ctx.fail(f"the session cookie {key[0]!r} is set without {wanted}"
                         + (" as Lax or Strict" if wanted.lower() == "samesite" else ""))
