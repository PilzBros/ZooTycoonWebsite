"""Print the settings that build.sh needs, as shell variable lines."""
import shlex
import sys

from wsk import config


def main():
    site = config.Site(config.site_dir(sys.argv[1]))
    values = {
        "SITE_ID": site.id,
        "SITE_DIR": site.dir,
        "SITE_PUBLIC": site.public,
        "SITE_URL": site.base_url,
        "SITE_HUGO": "1" if site["site"]["hugo"] else "0",
    }
    for k, v in values.items():
        print("%s=%s" % (k, shlex.quote(v)))


if __name__ == "__main__":
    main()
