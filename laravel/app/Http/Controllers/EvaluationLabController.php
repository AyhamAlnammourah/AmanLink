<?php
namespace App\Http\Controllers;
use App\Services\EvaluationLab;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
final class EvaluationLabController extends Controller {
 public function template(){return response()->download(base_path('../engine/tests/data/evaluation_v2_synthetic.csv'),'amanlink-evaluation-v2.csv',['Cache-Control'=>'no-store, private']);}
 public function run(Request $request,EvaluationLab $lab){
  $validator=\Illuminate\Support\Facades\Validator::make($request->only('consent'),['consent'=>'accepted'],['consent.*'=>__('eval_lab.consent_required')]);
  $file=$request->file('dataset');$request->replace([]);$request->query->replace([]);$validator->validate();
  if(!$file instanceof \Illuminate\Http\UploadedFile)throw ValidationException::withMessages(['dataset'=>__('eval_lab.invalid')]);
  try{$run=$lab->run($file,$request->user());return redirect()->route('evaluation.show',$run->id);}
  catch(ValidationException $e){throw $e;}catch(\Throwable){return back()->with('error',__('eval_lab.unavailable'));}
 }
}
