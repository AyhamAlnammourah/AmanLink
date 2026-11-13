<?php
namespace App\Http\Controllers;
use App\Services\Scan\{VishingScan,ScanFailure};
use App\Services\Web\FraudAdvice;
use Illuminate\Http\Request;
final class CallController extends Controller
{
    public function index(Request $request,FraudAdvice $advice) {
        if(in_array($request->query('lang'),['ar','en'],true)) app()->setLocale($request->query('lang'));
        return response()->view('fraud.call',['banks'=>$advice->banks()])->header('Cache-Control','no-store, private');
    }
    public function analyze(Request $request,VishingScan $scanner,FraudAdvice $advice)
    {
        if(in_array($request->input('lang'),['ar','en'],true)) app()->setLocale($request->input('lang'));
        $request->replace($request->only(['sector','asks','pressure','money_lost','bank_id']));
        $v=$request->validate(['sector'=>'required|in:bank,government,telecom,delivery,payment,other,unknown',
            'asks'=>'required|array|min:1|max:9','asks.*'=>'required|in:otp,cvv,password,card_data,remote_access,transfer,fee,none,unknown',
            'pressure'=>'required|in:urgent,threat,secrecy,none,unknown','money_lost'=>'nullable|boolean','bank_id'=>'nullable|integer|min:1'],['*'=>__('fraud.invalid')]);
        try {
            $result=$scanner->scan(['sector'=>$v['sector'],'asks'=>$v['asks'],'pressure'=>$v['pressure'],'money_lost'=>(bool)($v['money_lost'] ?? false)])->toArray();
            return response()->view('fraud.result',['result'=>$result,'advice'=>$advice->forResult($result,$v['bank_id'] ?? null)])->header('Cache-Control','no-store, private');
        } catch (ScanFailure $error) { return response()->view('fraud.result',['error'=>$error->getMessage()],503)->header('Cache-Control','no-store, private'); }
    }
}
