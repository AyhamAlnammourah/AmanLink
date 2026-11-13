<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class LegalRequest extends Model
{
    protected $guarded = ['id'];
    protected $casts = ['due_at'=>'datetime','closed_at'=>'datetime'];
    public function user() { return $this->belongsTo(User::class); }
}
