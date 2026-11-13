<?php
namespace App\Services\Web;
use App\Models\User;
final class ExperiencePreferences
{
    public function choose(User $user, ?string $level, bool $skip): void
    {
        if (!$skip && !in_array($level, ['normal', 'expert'], true)) {
            throw \Illuminate\Validation\ValidationException::withMessages(['experience_level' => __('experience.invalid')]);
        }
        $values = ['experience_level_chosen_at' => now()];
        if (!$skip) $values['experience_level'] = $level;
        $user->forceFill($values)->save();
    }
}
