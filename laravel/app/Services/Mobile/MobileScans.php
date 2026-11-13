<?php
namespace App\Services\Mobile;
use App\Models\User;
use App\Services\Scan\{LinkScan,FileScan,SmsScan,QrScan,DomainScan,EmailScan,BreachScan,ScanFailure};
use App\Services\Web\ConsentLedger;
final class MobileScans {
    public function run(string $type,array $v,User $user):array {
        try {
            if($type==='domain')app(ConsentLedger::class)->record($user,'lookup.registration.domain',true);
            $consent=(bool)($v['consent']??false);
            $scan=match($type){
                'link'=>app(LinkScan::class)->scan($v['url'],$consent,$user),
                'file'=>app(FileScan::class)->scan($v['file'],$consent,$user),
                'sms'=>app(SmsScan::class)->scan($v['message'],$consent,$user),
                'qr'=>app(QrScan::class)->scan($v['image'],$consent,$user),
                'domain'=>app(DomainScan::class)->scan($v['domain'],$user),
                'email'=>app(EmailScan::class)->scan($v['file'],(bool)($v['dns_consent']??false),$user),
                'breach'=>app(BreachScan::class)->scan($v['email'],$consent,$user),
            };
            return app(MobileScanResult::class)->make($scan->toArray());
        }catch(ScanFailure){throw new ApiProblem('unavailable',503);}
    }
}
