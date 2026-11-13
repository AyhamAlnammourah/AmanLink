<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;

class PreventSensitiveCaching
{
    public function handle(Request $request, Closure $next)
    {
        $response = $next($request);
        if ($request->user()) $response->headers->set('Cache-Control', 'no-store, private');
        return $response;
    }
}
