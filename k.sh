#!/usr/bin/env bash

set -x

BUCKET_NAME="awscomdaybg1-bucket-062416833194"

watch_src_path="$1"
watch_event_type="$2"
watch_object="$3"

mp3_path="${watch_src_path%.*}.mp3"

[[ "${watch_event_type}" != "modified" ]] && exit 0
[[ "${watch_object}" != "file" ]] && exit 0

echo 'Converting video to mp3'

ffmpeg -i "${watch_src_path}" "${mp3_path}"

echo "Uploading to S3"

aws s3 cp "${mp3_path}" "s3://${BUCKET_NAME}/${mp3_path}" --metadata '{"session_id": "infra-composer", "author": "Kristiyan Nikolov", "topic": "Rapid prototyping with Infrastructure Composer and Step Functions."}'
