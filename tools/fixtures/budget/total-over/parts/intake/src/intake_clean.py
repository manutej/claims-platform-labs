# Intake cleanup helpers.

import json

# Canonical form: sorted keys, no spaces.
def canon(obj):
    # keep ascii as-is
    text = json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
    )

    return text  # trailing comments do not remove the line

# end
