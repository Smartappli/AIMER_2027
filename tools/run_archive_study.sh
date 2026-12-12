#!/usr/bin/env bash
# Run from a Linux Docker host with separate reader and historical writer checkouts.
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: bash tools/run_archive_study.sh HISTORICAL_CHECKOUT NEW_OUTPUT_DIRECTORY" >&2
    exit 2
fi

study=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
historical=$(git -C "$1" rev-parse --show-toplevel)
writer_revision=$(git -C "$historical" rev-parse HEAD)
reader_revision=$(git -C "$study" rev-parse HEAD)
if [[ "$writer_revision" != 1e3aca3e07d3e455aa513328e3d84ad28bd88024 ]]; then
    echo "The historical writer checkout must be at 1e3aca3." >&2
    exit 2
fi
output=$(realpath -m -- "$2")
if [[ "$output" == "$study" || "$output" == "$study/"* ||
      "$output" == "$historical" || "$output" == "$historical/"* ]]; then
    echo "Choose a new results directory outside both source trees." >&2
    exit 2
fi
mkdir -p -- "$(dirname "$output")"
mkdir -- "$output"

docker build --target portal --iidfile "$output/writer-image-id.txt" "$historical"
docker build --target portal --iidfile "$output/reader-image-id.txt" "$study"
writer=$(cat "$output/writer-image-id.txt")
reader=$(cat "$output/reader-image-id.txt")
printf '{\n  "writer_revision": "%s",\n  "reader_revision": "%s",\n  "writer_image": "%s",\n  "reader_image": "%s"\n}\n' \
    "$writer_revision" "$reader_revision" "$writer" "$reader" > "$output/provenance.json"

run_image() {
    docker run --rm --pull=never --network none --read-only --cpus=1 \
        --tmpfs /tmp:rw,nosuid,nodev,size=256m,mode=1777 --user "$(id -u):$(id -g)" \
        -e DJANGO_SETTINGS_MODULE=AIMER2027.settings -e PYTHONDONTWRITEBYTECODE=1 \
        --mount "type=bind,source=$study/tools,target=/app/tools,readonly" \
        --mount "type=bind,source=$output,target=/results" "$@"
}

run_image "$reader" python manage.py test tools.test_archive_budget tools.test_archive_study \
    tools.test_archive_priority_comparison --noinput
run_image "$writer" python -m tools.archive_cohort /results/corpus
reports=()
named_reports=()
required_options=()
while IFS= read -r record; do
    required_options+=(--require-record "$record")
done < "$study/tools/fixtures/archive_required_records.txt"
mkdir -- "$output/required-records"
for repeat in 1 2 3 4 5; do
    report="/results/run-$repeat.json"
    run_image "$reader" python -m tools.archive_migration /results/corpus --output "$report"
    reports+=("$report")
    named_report="/results/required-records/run-$repeat.json"
    run_image "$reader" python -m tools.archive_migration /results/corpus \
        "${required_options[@]}" --output "$named_report"
    named_reports+=("$named_report")
done
run_image "$reader" python -m tools.archive_study_summary "${reports[@]}" \
    --csv /results/observations.csv > "$output/summary.json"
run_image "$reader" python -m tools.archive_study_summary "${named_reports[@]}" \
    --csv /results/required-records/observations.csv > "$output/required-records/summary.json"
run_image "$reader" python -m tools.archive_priority_comparison "${reports[0]}" "${named_reports[0]}" \
    > "$output/required-records/comparison.json"
echo ARCHIVE_SUMMARY_START
cat "$output/summary.json"
echo ARCHIVE_SUMMARY_END
cat "$output/required-records/comparison.json"
