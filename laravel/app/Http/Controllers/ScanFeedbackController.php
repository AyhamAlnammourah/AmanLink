<?php
namespace App\Http\Controllers;
use App\Models\ScanFeedback;
use App\Services\{EvaluationLab,ScanFeedbackService};
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
final class ScanFeedbackController extends Controller {
 public function store(Request $r,ScanFeedbackService $service){
  $v=\Illuminate\Support\Facades\Validator::make($r->only(['feedback_payload','assessment','expected','consent','store_raw','kind','content_permission']),[
   'feedback_payload'=>'required|string|max:65536','assessment'=>'required|in:correct,incorrect,unsure','expected'=>['required_if:assessment,incorrect','nullable',Rule::in(EvaluationLab::VERDICTS)],
   'consent'=>'accepted','store_raw'=>'nullable|boolean','kind'=>['nullable',Rule::in(EvaluationLab::KINDS)],'content_permission'=>'nullable|boolean'],['*'=>__('eval_lab.feedback_invalid')]);
  $r->replace([]);$r->query->replace([]);$values=$v->validate();$service->submit($r->user(),$values);return redirect()->route('feedback.mine')->with('success',__('eval_lab.feedback_saved'));
 }
 public function mine(Request $r,ScanFeedbackService $service){$service->prune();return view('evaluation.feedback',['items'=>ScanFeedback::where('user_id',$r->user()->id)->latest()->paginate(20),'admin'=>false]);}
 public function destroy(Request $r,int $feedback,ScanFeedbackService $service){$v=\Illuminate\Support\Facades\Validator::make($r->only('confirm'),['confirm'=>'accepted'],['confirm.*'=>__('eval_lab.consent_required')]);$r->replace([]);$r->query->replace([]);$v->validate();$service->withdraw($r->user(),$feedback);return redirect()->route('feedback.mine')->with('success',__('eval_lab.withdrawn'));}
 public function admin(ScanFeedbackService $service){$service->prune();return view('evaluation.feedback',['items'=>ScanFeedback::latest()->paginate(20),'admin'=>true]);}
 public function review(Request $r,ScanFeedback $feedback,ScanFeedbackService $service){
  $v=\Illuminate\Support\Facades\Validator::make($r->only(['status','label','kind','confirm']),['status'=>'required|in:approved,excluded','label'=>['required_if:status,approved','nullable',Rule::in(EvaluationLab::VERDICTS)],'kind'=>['required_if:status,approved','nullable',Rule::in(EvaluationLab::KINDS)],'confirm'=>'accepted'],['*'=>__('eval_lab.feedback_invalid')]);
  $r->replace([]);$r->query->replace([]);$service->review($feedback,$r->user(),$v->validate());return redirect()->route('feedback.admin');
 }
 public function export(ScanFeedbackService $service){return $service->export();}
}
