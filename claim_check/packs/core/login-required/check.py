from urllib.parse import urlsplit


def check(ctx, site, paths, signed_in, login_page):
    if not signed_in:
        ctx.cannot_run("signed_in is empty, so there is no session to compare with")
    for path in paths:
        ctx.case()
        member = site.call(path, headers=dict(signed_in)).value
        if member["status"] != 200:
            ctx.cannot_run(f"{path} answers {member['status']} even when signed in, so refusing proves nothing")
        visitor = site.call(path).value
        refused = visitor["status"] in (401, 403)
        sent_to_login = (visitor["status"] in (301, 302, 303, 307, 308)
                         and urlsplit(visitor["location"]).path == login_page)
        if not refused and not sent_to_login:
            where = f" to {visitor['location']}" if visitor["location"] else ""
            ctx.fail(f"{path} answers {visitor['status']}{where} without a login")
