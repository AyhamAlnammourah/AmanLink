<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;
final class SecurityHeaders {
 public function handle(Request $request,Closure $next):Response {
  if($request->isSecure() || app()->environment('production'))config(['session.secure'=>true]);
  if(app()->environment('production'))config(['app.debug'=>false]);
  return self::apply($request,$next($request));
 }
 public static function apply(Request $request,Response $response):Response {
  // Forwarded scheme becomes trustworthy only after TrustProxies runs inside the pipeline.
  if($request->isSecure() || app()->environment('production'))foreach($response->headers->getCookies() as $cookie)$response->headers->setCookie($cookie->withSecure(true));
  $response->headers->set('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://*.googleusercontent.com https://*.ggpht.com; font-src 'self'; connect-src 'self' https://api.pwnedpasswords.com; media-src 'self' blob:; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self' https://accounts.google.com");
  $response->headers->set('X-Content-Type-Options','nosniff');$response->headers->set('Referrer-Policy','no-referrer');
  $response->headers->set('X-Frame-Options','DENY');$response->headers->set('Permissions-Policy','camera=(self), microphone=(self), geolocation=()');
  $response->headers->remove('X-Powered-By');
  if(!headers_sent())header_remove('X-Powered-By');
  if($request->isSecure())$response->headers->set('Strict-Transport-Security','max-age=31536000');
  return $response;
 }
}
