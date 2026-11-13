<?php
namespace App\Http\Middleware;
use App\Services\Web\DataReauthentication;
use Closure;
use Illuminate\Http\Request;
final class RequireDataReauthentication {
 public function handle(Request $request,Closure $next){
  if(!app(DataReauthentication::class)->recent($request)) return redirect()->route('account.data')->with('error',__('rights.reauth_required'));
  return $next($request);
 }
}
