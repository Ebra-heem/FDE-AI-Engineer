<?php

use App\Models\ServiceAccount;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Schedule;

Artisan::command('agent:token {name} {--ability=*} {--days=90}', function () {
    $abilities = $this->option('ability');
    if ($abilities === [] || in_array('*', $abilities, true)) {
        $this->error('Name every ability, for example --ability=orders:read');

        return 1;
    }
    $account = ServiceAccount::firstOrCreate(['name' => $this->argument('name')]);
    $expires = now()->addDays((int) $this->option('days'));
    $token = $account->createToken($account->name, $abilities, $expires);
    $this->line($token->plainTextToken);  // shown once, stored only as a hash
})->purpose('Create a limited token for a program');

Artisan::command('agent:revoke {name}', function () {
    $account = ServiceAccount::where('name', $this->argument('name'))->firstOrFail();
    $this->info($account->tokens()->delete().' token(s) deleted');
})->purpose('Stop one program without touching any other');

Schedule::command('sanctum:prune-expired --hours=24')->daily();
