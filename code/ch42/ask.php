<?php
// In Laravel, inside the controller behind the login (composer require firebase/php-jwt)
$note = \Firebase\JWT\JWT::encode([
    'sub' => (string) $request->user()->id,
    'aud' => 'campus',
    'groups' => $request->user()->groups()->pluck('name')->all(),
    'exp' => now()->addMinute()->timestamp,
], config('services.campus.secret'), 'HS256');

$reply = Http::withToken($note)->timeout(40)
    ->post(config('services.campus.url').'/v1/questions', [
        'text' => $request->validate(['text' => 'required|string|max:500'])['text'],
    ]);
