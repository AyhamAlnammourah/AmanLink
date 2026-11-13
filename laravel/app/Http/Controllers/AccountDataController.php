<?php
namespace App\Http\Controllers;
use App\Services\Web\{AccountDataExport,DataReauthentication,ConsentLedger};
use Illuminate\Http\Request;
final class AccountDataController extends Controller {
 public function index(Request $request,DataReauthentication $auth){
  $locale=$request->query('lang',$request->session()->get('web_locale','ar'));
  if(in_array($locale,['ar','en'],true)){$request->session()->put('web_locale',$locale);app()->setLocale($locale);}
  return view('privacy.account-data',['recent'=>$auth->recent($request)]);
 }
 public function reauthenticate(Request $request,DataReauthentication $auth){
  abort_unless($request->user()->provider==='google' && $request->user()->provider_id && $request->user()->email_verified_at && !$request->user()->is_suspended,403);
  $auth->start($request);return redirect()->route('auth.google');
 }
 public function download(Request $request,AccountDataExport $export){
  $validator=\Illuminate\Support\Facades\Validator::make($request->only('format'),['format'=>'required|in:json,csv'],['format.*'=>__('rights.invalid_format')]);
  $request->replace([]);$request->query->replace([]);$v=$validator->validate();
  return $export->download($request->user(),$v['format']);
 }
 public function passwordConsent(Request $request,ConsentLedger $ledger){
  abort_if($request->user()->is_suspended,403);
  $validator=\Illuminate\Support\Facades\Validator::make($request->only('consent'),['consent'=>'accepted'],['consent.*'=>__('legal.consent_required')]);
  $request->replace([]);$request->query->replace([]);$validator->validate();
  $ledger->record($request->user(),'provider.hibp.password_range',true);
  return response()->json(['recorded'=>true])->header('Cache-Control','no-store, private');
 }
}
