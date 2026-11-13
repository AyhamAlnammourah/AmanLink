<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
use Laravel\Sanctum\PersonalAccessToken;
use App\Services\Mobile\ApiProblem;
final class MobileToken {
    public function handle(Request $r,Closure $next,string $ability){
        $u=$r->user();$t=$u?->currentAccessToken();
        if(!$t instanceof PersonalAccessToken)throw new ApiProblem('unauthenticated',401);
        if($u->is_suspended||$u->trashed())throw new ApiProblem('inactive_account',403);
        if(!$t->can('mobile')||!$t->can($ability))throw new ApiProblem('forbidden',403);
        return $next($r);
    }
}
