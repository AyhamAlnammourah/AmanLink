<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
use App\Rules\SupportedImage;
final class MobileScanRequest extends FormRequest {
    public function authorize():bool {return true;}
    public function rules():array {
        $consent=['consent'=>'nullable|boolean'];
        return match($this->route('scanner')){
            'link'=>['url'=>'required|string|max:2000']+$consent,
            'sms'=>['message'=>'required|string|max:5000']+$consent,
            'file'=>['file'=>'required|file|max:16384']+$consent,
            'qr'=>['image'=>['required','file','max:5120',new SupportedImage]]+$consent,
            'domain'=>['domain'=>'required|string|max:253','lookup_consent'=>'accepted'],
            'email'=>['file'=>'required|file|max:5120','dns_consent'=>'nullable|boolean'],
            'breach'=>['email'=>['required','email:rfc','max:254','not_regex:/[\x00-\x20\x7f]/'],'consent'=>'accepted'],
            default=>[],
        };
    }
}
