<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Symfony\Component\HttpFoundation\Response;

/** One row for every request: which program, for which customer, with what result. */
class AuditApiCall
{
    public function handle(Request $request, Closure $next): Response
    {
        return $next($request);
    }

    public function terminate(Request $request, Response $response): void
    {
        $customer = $request->route()?->originalParameter('customer');
        DB::table('api_audits')->insert([
            'account' => $request->user('sanctum')?->name,
            'acting_for' => mb_substr((string) $customer, 0, 12) ?: null,
            'path' => mb_substr($request->path(), 0, 255),
            'status' => $response->getStatusCode(),
            'request_id' => mb_substr((string) $request->header('X-Request-Id'), 0, 64),
        ]);
    }
}
