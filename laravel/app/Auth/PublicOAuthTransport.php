<?php
namespace App\Auth;
final class PublicOAuthTransport {
 private static ?\WeakMap $installed=null;
 public static function guard($client):void {
  $handler=$client->getConfig('handler');
  if(!$handler instanceof \GuzzleHttp\HandlerStack)throw new \RuntimeException('Pinned OAuth handler unavailable');
  self::$installed??=new \WeakMap;
  if(isset(self::$installed[$handler]))return;
  $handler->unshift(static fn(callable $next)=>static function($request,array $options)use($next){
   $host=$request->getUri()->getHost();
   if(!in_array($host,['oauth2.googleapis.com','openidconnect.googleapis.com','www.googleapis.com','graph.facebook.com'],true))throw new \RuntimeException('Unexpected OAuth endpoint');
   $safe=app(\App\Services\PublicDestination::class)->options((string)$request->getUri());
   $options=array_replace_recursive($options,$safe);
   return $next($request,$options);
  },'public_dns_pinning');
  self::$installed[$handler]=true;
 }
}
