<?php

use App\Http\Middleware\AuditApiCall;
use App\Models\Customer;
use App\Models\Order;
use Illuminate\Support\Facades\Route;

Route::middleware([
    AuditApiCall::class,
    'auth:sanctum',
    'abilities:orders:read',
    'throttle:agent',
])->prefix('v1/customers/{customer}')->scopeBindings()->group(function () {
    Route::get('orders', fn (Customer $customer) => [
        'data' => $customer->orders()->latest('id')->limit(20)->get(),
    ]);
    // scopeBindings: an order of another customer is a 404, not a 403
    Route::get('orders/{order}', fn (Customer $customer, Order $order) => [
        'data' => $order,
    ]);
});

Route::post('v1/customers/{customer}/orders/{order}/cancel', fn () => abort(501))
    ->middleware([AuditApiCall::class, 'auth:sanctum', 'abilities:orders:cancel']);
