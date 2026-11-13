<?php
namespace App\Services;
use Symfony\Component\HttpFoundation\IpUtils;
class PublicDestination {
 public function options(string $url):array {
  $u=parse_url($url);$host=$u['host']??'';
  if(($u['scheme']??'')!=='https' || !$host || ($u['port']??443)!==443 || isset($u['user']) || isset($u['pass']))throw new \RuntimeException('Blocked public destination');
  $ips=$this->resolve($host);
  if(!$ips || array_filter($ips,fn($ip)=>!$this->publicIp($ip)))throw new \RuntimeException('Public DNS unavailable');
  if(!extension_loaded('curl'))throw new \RuntimeException('Pinned OAuth requires curl');
  $ip=str_contains($ips[0],':')?'['.$ips[0].']':$ips[0];
  return ['curl'=>[CURLOPT_RESOLVE=>[$host.':443:'.$ip]],'allow_redirects'=>false,'proxy'=>'','debug'=>false,'verify'=>true];
 }
 public function publicIp(string $ip):bool {
  return filter_var($ip,FILTER_VALIDATE_IP,FILTER_FLAG_GLOBAL_RANGE)!==false
   && !IpUtils::checkIp($ip,['224.0.0.0/4','100.64.0.0/10','::ffff:0:0/96','2002::/16','2001::/32','64:ff9b::/96','64:ff9b:1::/48','fec0::/10']);
 }
 protected function resolve(string $host):array {
  if(filter_var($host,FILTER_VALIDATE_IP))return [$host];
  $ips=[];foreach(dns_get_record($host,DNS_A|DNS_AAAA)?:[] as $row){if(isset($row['ip']))$ips[]=$row['ip'];if(isset($row['ipv6']))$ips[]=$row['ipv6'];}return $ips;
 }
}
