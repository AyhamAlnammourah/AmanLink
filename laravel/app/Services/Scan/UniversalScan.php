<?php
namespace App\Services\Scan;

use App\Models\{User,ScanResult};
use App\Services\Web\ConsentLedger;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Validation\ValidationException;

final class UniversalScan {
    private function invalid(string $key):never {throw ValidationException::withMessages(['input'=>__('smart.'.$key)]);}
    public function run(string $text,?UploadedFile $file,User $user,array $v):array {
        if($user->is_suspended||$user->trashed())throw new \Illuminate\Auth\Access\AuthorizationException;
        if(!filter_var($v['confirmed']??false,FILTER_VALIDATE_BOOL)||!is_string($v['auto_receipt']??null))$this->invalid('choose');
        $c=app(Detector::class)->restore($v['auto_receipt'],$text,$file,$user);$d=$c['detection'];$m=$c['material'];
        $scanner=$v['scanner_override']??$d['routed_scanner'];
        if(!in_array($scanner,$d['alternatives'],true)||($c['requires_choice']&&!isset($v['scanner_override'])))$this->invalid('choose');
        if($scanner==='breach'&&!filter_var($v['breach_consent']??false,FILTER_VALIDATE_BOOL))$this->invalid('breach_permission');
        if($scanner==='domain'&&!filter_var($v['lookup_consent']??false,FILTER_VALIDATE_BOOL))$this->invalid('registration_permission');
        $parts=[];$successful=0;$deadline=microtime(true)+120;$ledger=app(ConsentLedger::class);$consent=filter_var($v['consent']??false,FILTER_VALIDATE_BOOL);$qrUrls=[];
        $add=function(string $part,callable $callback)use(&$parts,&$successful,$deadline){
            try{if(microtime(true)>$deadline)throw new ScanFailure('smart.unavailable');$r=$callback()->toArray();$successful++;}
            catch(ScanFailure){$r=['scan_type'=>$part==='qr_destination'?'link':$part,'threat_level'=>'use_caution','summary'=>__('smart.unavailable'), 'indicators'=>[],
                'details'=>['analysis_status'=>'inconclusive','verdict_available'=>false], 'evidence'=>[['signal'=>'part_unavailable','explanation'=>['ar'=>__('smart.unavailable',[],'ar'),'en'=>__('smart.unavailable',[],'en')],'source'=>'Universal scanner service availability']]];}
            $parts[]=['part'=>$part,'result'=>$r];return $r;
        };
        $wantAll=$scanner==='combined';
        if(($scanner==='qr'||$wantAll)&&$m['payloads']){
            foreach($m['payloads'] as $payload){
                $r=$add('qr',fn()=>app(QrScan::class)->decoded($payload));
                $url=$r['details']['full_url']??null;
                if(is_string($url)&&strlen($url)<=2000)$qrUrls[]=$url;
            }
            $qrUrls=array_slice(array_values(array_unique($qrUrls)),0,5);
            if($consent&&$qrUrls){
                $ledger->providers($user,'qr',true);
                foreach(array_slice($qrUrls,0,$wantAll&&$m['text_scanner']==='link'?4:5) as $url){
                    $allowed=false;foreach($parts as $p)if(($p['result']['details']['full_url']??null)===$url&&($p['result']['details']['reputation_allowed']??false))$allowed=true;
                    if($allowed)$add('qr_destination',fn()=>app(LinkScan::class)->scan($url,true));
                }
            }
        }
        $textScanner=$m['text_scanner'];$fileScanner=$m['file_scanner'];
        $wantMessage=$scanner==='message'||($wantAll&&($textScanner==='message'||trim($m['ocr_text'])!==''));
        if($wantMessage){
            $typedForMessage=$wantAll&&$textScanner==='email'?'':$text;
            $message=trim($typedForMessage.($m['ocr_text']!==''?"\n".$m['ocr_text']:''));
            if(mb_strlen($message)>10000)$this->invalid('combined_limit');
            if($message==='')$this->invalid('invalid');
            $qrEvidence=$qrUrls?Crypt::encryptString(json_encode(['user_id'=>$user->id,'expires_at'=>now()->addMinutes(5)->timestamp,'urls'=>$qrUrls,'coverage_limited'=>$m['coverage_limited']],JSON_THROW_ON_ERROR)):null;
            $add('message',fn()=>app(MessageScan::class)->scan($message,'other',$consent,$user,$qrEvidence,persist:false));
        }
        if($scanner==='link'||($wantAll&&$textScanner==='link')){$ledger->providers($user,'link',$consent);$add('link',fn()=>app(LinkScan::class)->scan(trim($text),$consent));}
        if($scanner==='domain'){$ledger->record($user,'lookup.registration.domain',true);$add('domain',fn()=>app(DomainScan::class)->scan(trim($text)));}
        if($scanner==='breach'){$ledger->providers($user,'breach',true);$add('breach',fn()=>app(BreachScan::class)->scan(trim($text),true));}
        $emailText=$scanner==='email'&&!$file||($wantAll&&$textScanner==='email');
        if($emailText){
            $path=tempnam(sys_get_temp_dir(),'amanlink-mail-');
            try{file_put_contents($path,$text);$mail=new UploadedFile($path,'message.eml','message/rfc822',null,true);$dns=filter_var($v['dns_consent']??false,FILTER_VALIDATE_BOOL);$ledger->providers($user,'email',$dns);$add('email',fn()=>app(EmailScan::class)->scan($mail,$dns));}
            finally{if(is_file($path))unlink($path);}
        }
        if($file&&($scanner==='email'||($wantAll&&$fileScanner==='email'))){$dns=filter_var($v['dns_consent']??false,FILTER_VALIDATE_BOOL);$ledger->providers($user,'email',$dns);$add('email',fn()=>app(EmailScan::class)->scan($file,$dns));}
        if($file&&($scanner==='file'||($wantAll&&$fileScanner==='file'))){$ledger->providers($user,'file',$consent);$add('file',fn()=>app(FileScan::class)->scan($file,$consent));}
        if(!$successful)throw new ScanFailure('smart.unavailable');
        $incomplete=$m['coverage_limited'];$level='no_warning';$evidence=[];
        foreach($parts as $p){
            $r=$p['result'];$status=$r['details'];
            $incomplete=$incomplete||!app(\App\Services\Mobile\MobileScanResult::class)->make($r)['verdict_available'];
            if($r['threat_level']==='potential_threat')$level='potential_threat';elseif($r['threat_level']==='use_caution'&&$level==='no_warning')$level='use_caution';
            foreach($r['evidence']??$status['evidence']??[] as $item)$evidence[]=$item+['part'=>$p['part'],'part_verdict'=>$r['threat_level']];
        }
        if($m['structure_mismatch']){
            if($level==='no_warning')$level='use_caution';$incomplete=true;
            $evidence[]=['signal'=>'structure_mismatch','part_verdict'=>'use_caution','source'=>'Bounded container structure checks','explanation'=>['ar'=>__('smart.evidence.structure_mismatch',[],'ar'),'en'=>__('smart.evidence.structure_mismatch',[],'en')]];
        }
        if($m['coverage_limited'])$evidence[]=['signal'=>'detection_coverage','source'=>'Local OCR/QR/archive inspection availability','explanation'=>['ar'=>__('smart.evidence.coverage_limited',[],'ar'),'en'=>__('smart.evidence.coverage_limited',[],'en')]];
        if($incomplete&&$level==='no_warning')$level='use_caution';
        $rank=['potential_threat'=>2,'use_caution'=>1,'no_warning'=>0];usort($evidence,fn($a,$b)=>($rank[$b['part_verdict']??'no_warning'])<=>($rank[$a['part_verdict']??'no_warning']));
        $resultType=count($parts)===1?$parts[0]['result']['scan_type']:'message';
        $result=['scan_type'=>$resultType,'threat_level'=>$level,'summary'=>__('smart.result_guidance'),'summary_ar'=>__('smart.result_guidance',[],'ar'),'indicators'=>[],
            'evidence'=>array_slice($evidence,0,200),'details'=>['analysis_status'=>$incomplete?'inconclusive':'ok','verdict_available'=>!$incomplete||$level==='potential_threat','parts'=>$parts,'qr_urls'=>$qrUrls]];
        if(count($parts)===1)$result['details']=array_replace($parts[0]['result']['details'],$result['details']);
        if($resultType==='domain')$result['details']['verdict_available']=false;
        // Exactly one safe metadata row; no raw material, names, URL, parts or receipts.
        $recordType=in_array($resultType,['link','file','qr','domain','email','breach'],true)?$resultType:'sms';
        ScanResult::create(['user_id'=>$user->id,'scan_type'=>$recordType,'threat_level'=>$level,'summary'=>__('smart.saved'), 'details'=>[
            'analysis_mode'=>'universal','detected_type'=>$d['type'],'routed_scanner'=>$scanner,'part_count'=>count($parts),'qr_count'=>count($m['payloads']),
            'evidence_count'=>count($evidence),'analysis_status'=>$incomplete?'inconclusive':'ok']]);
        return ['result'=>$result,'detection'=>$d,'parts'=>$parts];
    }
}
