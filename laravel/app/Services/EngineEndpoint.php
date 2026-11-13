<?php
namespace App\Services;
use Symfony\Component\HttpFoundation\IpUtils;
class EngineEndpoint {
 public function options():array {
  $base=config('services.engine_url');$u=parse_url($base);
  if(!$u || !in_array($u['scheme']??'',['http','https'],true) || empty($u['host']) || isset($u['user']) || isset($u['pass']) || isset($u['query']) || isset($u['fragment']))throw new \RuntimeException('Invalid private engine endpoint');
  $host=trim($u['host'],'[]');$port=$u['port']??($u['scheme']==='https'?443:80);
  $ips=$host==='localhost'?['127.0.0.1']:(filter_var($host,FILTER_VALIDATE_IP)?[$host]:$this->resolve($host));
  if(!$ips || array_filter($ips,fn($ip)=>!IpUtils::checkIp($ip,['127.0.0.0/8','::1','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','fc00::/7'])))throw new \RuntimeException('Engine must use a private network endpoint');
  if($u['scheme']==='http' && array_filter($ips,fn($ip)=>!IpUtils::checkIp($ip,['127.0.0.0/8','::1'])))throw new \RuntimeException('Remote private engine requires HTTPS');
  $options=['allow_redirects'=>false,'verify'=>true,'proxy'=>'','debug'=>false];
  if(!filter_var($host,FILTER_VALIDATE_IP)){
   if(!extension_loaded('curl'))throw new \RuntimeException('DNS pinning requires curl');
   $address=str_contains($ips[0],':')?'['.$ips[0].']':$ips[0];$options['curl']=[CURLOPT_RESOLVE=>[$host.':'.$port.':'.$address]];
  }
  return $options;
 }
 protected function resolve(string $host):array {return gethostbynamel($host)?:[];}
}
