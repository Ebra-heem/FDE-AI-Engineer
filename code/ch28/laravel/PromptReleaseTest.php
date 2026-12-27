<?php

namespace Tests\Feature;

use Tests\TestCase;

/** Free and offline: it reads two files and never calls a model. */
class PromptReleaseTest extends TestCase
{
    public function test_the_live_prompt_is_the_one_that_was_measured(): void
    {
        $prompt = config('assistant.prompt_file');
        $sheet = json_decode(
            file_get_contents(config('assistant.baseline_file')),
            true,
            flags: JSON_THROW_ON_ERROR,
        );

        $this->assertSame(
            $sheet['prompt'],
            hash_file('sha256', $prompt),
            'The prompt changed after its last exam. Run evaluate.py and gate.py.',
        );
    }
}
