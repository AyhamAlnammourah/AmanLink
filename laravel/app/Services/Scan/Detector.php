<?php
namespace App\Services\Scan;

use App\Models\User;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Validation\ValidationException;

final class Detector {
    public function __construct(private ScanGateway $gateway) {}
    private function fail(string $key='invalid'):never {throw ValidationException::withMessages(['input'=>__('smart.'.$key)]);}
    private function finding(string $signal,string $source):array {return ['signal'=>$signal,'explanation'=>['ar'=>__('smart.evidence.'.$signal,[],'ar'),'en'=>__('smart.evidence.'.$signal,[],'en')],'source'=>$source];}
    public function validate(string $text,?UploadedFile $file):void {
        if(!mb_check_encoding($text,'UTF-8')||mb_strlen($text)>10000||str_contains($text,"\0"))$this->fail();
        if(!trim($text)&&!$file)$this->fail();
        if($file&&(!$file->isValid()||!$file->getSize()||$file->getSize()>16*1024*1024||strlen($file->getClientOriginalName())>255))$this->fail();
    }
    public function fingerprint(string $text,?UploadedFile $file):string {
        $this->validate($text,$file);
        return hash('sha256',json_encode([$text,$file?hash_file('sha256',$file->getRealPath()):null,$file?->getClientOriginalName()],JSON_THROW_ON_ERROR));
    }
    private function textDetection(string $text,bool $part=false):array {
        $value=trim($text);$headers=[];preg_match_all('/^(From|To|Subject|Received|Return-Path|Authentication-Results|Message-ID|MIME-Version|DKIM-Signature):/im',substr($value,0,2048),$headers);
        $fields=array_unique(array_map('strtolower',$headers[1]));$identity=(bool)array_intersect($fields,['from','received','return-path','authentication-results']);
        if($identity&&count($fields)>=2)return ['email','medium',['mail_headers'],['email','message'],'email',false];
        if(filter_var($value,FILTER_VALIDATE_EMAIL))return $part?['message','medium',['message_text'],['message'],'message',false]:['email_address','high',['email_syntax'],['breach','message'],'breach',false];
        if(!preg_match('/\s/u',$value)&&(str_contains($value,'.')||preg_match('/^(https?:|javascript:|data:)/i',$value))){
            $f=$this->gateway->json('extract/auto-text',['text'=>$value]);
            if(($f['single_url']??false)===true){if(mb_strlen($value)>2000)$this->fail('url_limit');$bare=($f['bare_domain']??false)===true;$ambiguous=($f['filename_like_domain']??false)===true;
                return [$ambiguous?'ambiguous':($bare?'bare_domain':'link'),$ambiguous?'low':'high',['url_syntax','public_suffix'],$bare?['link','domain','message']:['link','message'],'link',$ambiguous];}
            return ['ambiguous','low',['unknown_suffix'],['message','link'],'message',true];
        }
        return [$identity?'ambiguous':'message',$identity?'low':'medium',[$identity?'partial_headers':'message_text'],$identity?['message','email']:['message'],'message',$identity];
    }
    public function prepare(string $text,?UploadedFile $file,User $actor):array {
        $this->validate($text,$file);$signals=[];$material=['ocr_text'=>'','payloads'=>[],'coverage_limited'=>false,'file_scanner'=>null,'text_scanner'=>null,'file_type'=>null,'structure_mismatch'=>false];$choice=false;
        if(trim($text)){
            [$type,$confidence,$signals,$alternatives,$scanner,$choice]=$this->textDetection($text,$file!==null);
            $material['text_scanner']=$scanner==='breach'&&$file?'message':$scanner;
        }
        if($file){
            $stream=fopen($file->getRealPath(),'rb');try{$prefix=fread($stream,2048);}finally{fclose($stream);}
            $mime=(new \finfo(FILEINFO_MIME_TYPE))->buffer($prefix);
            if(str_starts_with((string)$mime,'image/')&&$file->getSize()>5*1024*1024)$this->fail('image_limit');
            $probe=$this->gateway->decode($this->gateway->upload('extract/auto-probe','file',$file,timeout:75));
            if(($probe['reject_archive']??false)===true)$this->fail('archive_limit');
            if(!is_string($probe['text']??null)||mb_strlen($probe['text'])>10000||!is_array($probe['payloads']??null)||count($probe['payloads'])>10)$this->fail('unavailable');
            foreach($probe['payloads'] as $payload)if(!is_string($payload)||!strlen($payload)||mb_strlen($payload)>8192)$this->fail('unavailable');
            $material['ocr_text']=$probe['text'];$material['payloads']=$probe['payloads'];$material['coverage_limited']=(bool)($probe['coverage_limited']??false)||(bool)($probe['archive_limited']??false);
            $material['structure_mismatch']=($probe['structure_mismatch']??false)===true;
            $ext='.'.strtolower(pathinfo($file->getClientOriginalName(),PATHINFO_EXTENSION));
            $disguised=($probe['executable']??false)&&!in_array($ext,$probe['extensions']??[],true);
            if($disguised)$material['structure_mismatch']=true;
            $fileSignals=['content_magic'];
            if($material['structure_mismatch']||$disguised){$fileType='risky_file';$fileScanner='file';$confidence='high';$fileSignals[]='structure_mismatch';}
            elseif(($probe['image']??false)===true){
                $qr=count($material['payloads'])>0;$ocr=trim($material['ocr_text'])!=='';
                $fileType=$qr?($ocr?'mixed_image':'qr_image'):($ocr?'screenshot':'image');$fileScanner=$qr?($ocr?'combined':'qr'):($ocr?'message':'file');$confidence=$qr?'high':($ocr?'medium':'low');
                if($qr)$fileSignals[]='qr_decoded';if($ocr)$fileSignals[]='ocr_text';
            }else{
                $candidateHeaders=[];preg_match_all('/^(From|To|Subject|Received|Return-Path|Authentication-Results|Message-ID|MIME-Version|DKIM-Signature):/im',$prefix,$candidateHeaders);
                $h=array_unique(array_map('strtolower',$candidateHeaders[1]));$mail=count($h)>=2&&(bool)array_intersect($h,['from','received','authentication-results','return-path'])&&!str_contains($prefix,"\0");
                $fileType=$mail?'email':'file';$fileScanner=$mail?'email':'file';$confidence=$mail?'medium':(($probe['unknown']??true)?'low':'high');
                if($mail)$fileSignals[]='mail_headers';elseif($probe['unknown']??true)$fileSignals[]='unknown_binary';
            }
            if($material['coverage_limited'])$fileSignals[]='coverage_limited';
            if(str_starts_with((string)$mime,'image/')&&$fileScanner==='file'&&!$material['structure_mismatch'])$fileSignals[]='image_fallback';
            $material['file_scanner']=$fileScanner;$material['file_type']=$fileType;
            if(trim($text)){
                $type='multipart';$scanner='combined';$choice=true;$alternatives=array_values(array_unique(['combined',$fileScanner,$material['text_scanner']]));$signals=array_merge($signals,$fileSignals,['multipart']);
            }else{
                $type=$fileType;$scanner=$fileScanner;$signals=$fileSignals;$alternatives=array_values(array_unique([$scanner,'file',...($material['payloads']?['qr']:[]),...(trim($material['ocr_text'])?['message']:[])]));
            }
        }
        $evidence=array_map(fn($s)=>$this->finding($s,'Local content/signature/structure routing checks'),array_unique($signals));
        $detection=new DetectionResult($type,$confidence,$evidence,$alternatives,$scanner);
        $capture=['user_id'=>$actor->id,'policy_version'=>config('legal.version'),'expires_at'=>now()->addMinutes(10)->timestamp,'fingerprint'=>$this->fingerprint($text,$file),'detection'=>$detection->toArray(),'material'=>$material,'requires_choice'=>$choice];
        app(\App\Services\SecurityAudit::class)->record('input.detected', 'info', ['scan_type' => $type, 'count' => count($alternatives)], auth()->id());
        return ['detection'=>$detection,'auto_receipt'=>Crypt::encryptString(json_encode($capture,JSON_THROW_ON_ERROR)),'requires_choice'=>$choice,'coverage_limited'=>$material['coverage_limited']];
    }
    public function restore(string $receipt,string $text,?UploadedFile $file,User $actor):array {
        $fingerprint=$this->fingerprint($text,$file);
        try{$capture=json_decode(Crypt::decryptString($receipt),true,64,JSON_THROW_ON_ERROR);
            if(($capture['user_id']??null)!==$actor->id||($capture['policy_version']??null)!==config('legal.version')||($capture['expires_at']??0)<=now()->timestamp||!hash_equals($fingerprint,$capture['fingerprint']??''))throw new \RuntimeException;
        }catch(\Throwable){$this->fail('expired');}
        return $capture;
    }
    public function display(DetectionResult|array $detection,bool $expert):array {
        $d=$detection instanceof DetectionResult?$detection->toArray():$detection;
        $out=['type'=>$d['type'],'routed_scanner'=>$d['routed_scanner'],'alternatives'=>$d['alternatives'],'type_label'=>__('smart.types.'.$d['type']),'scanner_label'=>__('smart.scanners.'.$d['routed_scanner'])];
        if($expert)$out+=['confidence'=>$d['confidence'],'evidence'=>$d['evidence']];
        return $out;
    }
}
