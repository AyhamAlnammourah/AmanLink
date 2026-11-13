<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
final class UniversalQuota {
    public function handle(Request $r,Closure $next){return $r->input('phase','detect')==='run'?app(ScanQuota::class)->handle($r,$next):$next($r);}
}
