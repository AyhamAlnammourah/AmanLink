<?php
namespace App\Services\Scan;
use App\Services\{TechnicalResponse};
use App\Services\Mobile\MobileScanResult;
use App\Services\Web\ScanPresentation;
final class UniversalPresentation {
    public function web(array $out,bool $expert):array {
        $parts=[];foreach($out['parts'] as $p)$parts[]=['label'=>__('smart.scanners.'.($p['part']==='qr_destination'?'link':$p['part'])),'view'=>app(MobileScanResult::class)->make($p['result'])];
        $presentation=app(ScanPresentation::class)->make($out['result'],$expert);
        foreach($parts as $index=>$part)if($part['view']['verdict_available']&&$part['view']['verdict']===$out['result']['threat_level']){
            $presentation['action']=$part['view']['recommended_action'][app()->getLocale()];
            $primaryAdvice=app(\App\Services\Web\FraudAdvice::class)->forResult($out['parts'][$index]['result']);if ($presentation['fraud_advice']) $presentation['fraud_advice']['steps']=$primaryAdvice['steps'];break;
        }
        return ['presentation'=>$presentation,'parts'=>$parts,'detection'=>app(Detector::class)->display($out['detection'],$expert),
            'expert'=>$expert,'technical'=>$expert?json_encode(TechnicalResponse::redact($out['result']),JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE):null];
    }
    public function mobile(array $out):array {
        $parts=[];foreach($out['parts'] as $p)$parts[]=app(MobileScanResult::class)->make($p['result']);
        $result=app(MobileScanResult::class)->make($out['result']);
        if($result['verdict_available'])foreach($parts as $part)if($part['verdict']===$result['verdict']){$result['recommended_action']=$part['recommended_action'];break;}
        return ['detection'=>app(Detector::class)->display($out['detection'],false),'result'=>$result,'parts'=>$parts];
    }
}
