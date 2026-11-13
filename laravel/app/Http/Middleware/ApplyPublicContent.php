<?php
namespace App\Http\Middleware;
final class ApplyPublicContent {public function handle($request,\Closure $next){app(\App\Services\Web\PublicContent::class)->apply();return $next($request);}}
