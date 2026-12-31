#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
failed=0
run() {
    echo "== $1"
    docker run --rm --network none -e MICROPYPATH=/tests:.frozen -v "$PWD/$1:/src:ro" -v "$PWD/tests:/tests:ro" \
        --tmpfs /tmp --entrypoint sh micropython/unix \
        -c "cp -r /src /tmp/app && cd /tmp/app && micropython $2" || failed=1
}
run Epidemic /tests/test_epidemic.py
run ISSMapLocator /tests/test_iss.py
run OledWithTemp /tests/test_oled.py
run LedRound7PinScreen /tests/test_round7.py
echo "== LedRoundScreen128-7Pin"
(cd LedRoundScreen128-7Pin && python3 modules/homelab.py) || failed=1
exit $failed
