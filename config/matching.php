<?php

$appKey = env('APP_KEY');

return [
    'url' => env('MATCHING_API_URL', 'http://127.0.0.1:8014'),
    'token' => env('MATCHING_LARAVEL_TOKEN')
        ?: ($appKey ? hash_hmac('sha256', 'raymoch-matching-gateway', $appKey) : null),
];
