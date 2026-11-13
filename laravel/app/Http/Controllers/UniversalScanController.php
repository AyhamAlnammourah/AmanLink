<?php
namespace App\Http\Controllers;
use App\Services\Scan\{Detector,UniversalScan,UniversalPresentation,ScanFailure};
use App\Services\Mobile\{ApiResponse,ApiProblem};
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\ValidationException;

final class UniversalScanController extends Controller {
    public function index(){return response()->view('smart.index')->header('Cache-Control','no-store, private');}
    private function values(Request $r,bool $run):array {
        abort_if($r->user()->is_suspended,403);
        $v=$r->only(['text','auto_receipt','confirmed','scanner_override','consent','breach_consent','lookup_consent','dns_consent','phase']);$v['file']=$r->file('file')??$r->input('file');
        $rules=['text'=>'nullable|string|max:10000','file'=>'nullable|file|max:16384','phase'=>'nullable|in:detect,run'];
        if($run)$rules+=['auto_receipt'=>'required|string|max:1048576','confirmed'=>'accepted','scanner_override'=>'nullable|in:link,domain,message,email,file,qr,breach,combined','consent'=>'nullable|boolean','breach_consent'=>'nullable|boolean','lookup_consent'=>'nullable|boolean','dns_consent'=>'nullable|boolean'];
        $validator=Validator::make($v,$rules,['*'=>__('smart.invalid')]);$r->replace([]);$r->query->replace([]);return $validator->validate();
    }
    private function cleanup($file):void {if($file&&is_uploaded_file($file->getPathname()))@unlink($file->getPathname());}
    public function detect(Request $r,Detector $detector){
        $v=$this->values($r,false);$file=$v['file']??null;
        try{
            $out=$detector->prepare($v['text']??'',$file,$r->user());$out['detection']=$detector->display($out['detection'],$r->user()->prefersExpertView());
            if($r->expectsJson())return response()->json(['status'=>'detected']+$out)->header('Cache-Control','no-store, private');
            return response()->view('smart.review',$out+['text'=>$v['text']??'','needsFile'=>$file!==null])->header('Cache-Control','no-store, private');
        }catch(ScanFailure $error){$invalid=in_array($error->translationKey,['scan_service.invalid_input','scan_service.too_large'],true);return response()->json(['message'=>__($invalid?'smart.invalid':'smart.unavailable')],$invalid?422:503)->header('Cache-Control','no-store, private');}
        finally{$this->cleanup($file);}
    }
    public function run(Request $r,UniversalScan $scanner){
        $v=$this->values($r,true);$file=$v['file']??null;
        try{$out=$scanner->run($v['text']??'',$file,$r->user(),$v);$view=app(UniversalPresentation::class)->web($out,$r->user()->prefersExpertView());return $r->expectsJson()?response()->json($view)->header('Cache-Control','no-store, private'):response()->view('smart.result',$view)->header('Cache-Control','no-store, private');}
        catch(ScanFailure){return response()->view('scan.result',['error'=>__('smart.unavailable')],503)->header('Cache-Control','no-store, private');}
        finally{$this->cleanup($file);}
    }
    public function api(Request $r,Detector $detector,UniversalScan $scanner){
        $run=$r->input('phase','detect')==='run';$v=$this->values($r,$run);$file=$v['file']??null;
        try{
            if(!$run){$out=$detector->prepare($v['text']??'',$file,$r->user());$out['detection']=$detector->display($out['detection'],false);return ApiResponse::data(['status'=>'detected']+$out);}
            return ApiResponse::data(['status'=>'scanned']+app(UniversalPresentation::class)->mobile($scanner->run($v['text']??'',$file,$r->user(),$v)));
        }catch(ScanFailure $error){$invalid=in_array($error->translationKey,['scan_service.invalid_input','scan_service.too_large'],true);throw new ApiProblem($invalid?'validation_failed':'unavailable',$invalid?422:503);}
        finally{$this->cleanup($file);}
    }
}
