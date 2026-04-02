#!/bin/bash

if [ -z "$1" ]; then
    echo "Usage: ./patch.sh <version> (1.4.3|1.4.7|1.4.9)"
    exit 1
fi

version=$1
if [ "$version" != "1.4.3" ] && [ "$version" != "1.4.7" ] && [ "$version" != "1.4.9" ]; then
    echo "Invalid version. Please use 1.4.3, 1.4.7 or 1.4.9"
    exit 1
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
container_name=$(docker ps | grep web | awk '{print $1}')

if [ -n "$container_name" ]; then
    docker cp $script_dir/about_$version.inc $container_name:/var/www/html/webmail/program/steps/settings/about.inc
    docker exec -it $container_name chown 501:cdrw /var/www/html/webmail/program/steps/settings/about.inc
    docker cp $script_dir/rcube_washtml_$version.php $container_name:/var/www/html/webmail/program/lib/Roundcube/rcube_washtml.php
    docker exec -it $container_name chown 501:cdrw /var/www/html/webmail/program/lib/Roundcube/rcube_washtml.php
else
    echo "No container found with 'web' in its name."
fi

echo "Patch $version applied successfully."

