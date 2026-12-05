"""Optional local end-to-end verification with installed Edge; no browser downloads.

Run the backend on :8000 and Vite on :5173 first. Playwright is a test-only tool.
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def main():
    expect.set_options(timeout=30000)
    output = Path(__file__).resolve().parent / 'results/phase4'
    examples = json.loads((output.parents[1] / 'gui_examples.json').read_text(encoding='utf-8'))['examples']
    observations, errors = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport=dict(width=1440, height=1100))
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:5173')
        expect(page.get_by_role('img')).to_be_visible()
        page.get_by_role('button', name='Next generation →', exact=True).click()
        expect(page.get_by_text('Generation 1', exact=True)).to_be_visible()
        page.get_by_role('button', name='Neural Network', exact=True).click()
        expect(page.get_by_role('group', name='Editable initial configuration')).to_be_visible()
        for example in examples:
            page.get_by_label('Curated demonstration', exact=True).select_option(example['id'])
            with page.expect_response('**/api/ml/predict') as response:
                page.get_by_role('button', name='Predict with Neural Network', exact=True).click()
            prediction = response.value.json()
            assert response.value.status == 200
            expect(page.get_by_text('Estimated probability:', exact=False)).to_be_visible()
            # Verification is explicitly triggered only after inference completes.
            with page.expect_response('**/api/ml/verify') as response:
                page.get_by_role('button', name='Verify with Simulator', exact=True).click()
            truth = response.value.json()
            assert response.value.status == 200
            correct = prediction['label'] == truth['label']
            text = 'NN prediction matches exact result.' if correct else 'NN prediction is incorrect for this configuration.'
            expect(page.get_by_text(text, exact=True)).to_be_visible()
            observations.append(dict(example=example['id'], prediction=prediction, truth=truth['label'], correct=correct))
            if not correct:
                page.screenshot(path=str(output / f'{example["automaton"]}-incorrect.png'), full_page=True)
        # A cell edit invalidates both previously displayed results.
        page.get_by_role('group', name='Editable initial configuration').get_by_role('button').first.click()
        expect(page.get_by_text('Estimated probability:', exact=False)).to_have_count(0)
        expect(page.get_by_text('Not simulated.', exact=False)).to_be_visible()
        page.get_by_role('button', name='Generate seeded initial grid', exact=True).click()
        expect(page.get_by_text('P1 random seed 2026, activity 0.05', exact=True)).to_be_visible()
        page.get_by_role('button', name='Experimental results', exact=True).click()
        expect(page.get_by_role('heading', name='Experimental results', exact=True)).to_be_visible()
        expect(page.get_by_text('69.50%', exact=True).first).to_be_visible()
        expect(page.get_by_text('4.76%', exact=True)).to_be_visible()
        expect(page.locator('.learning-curves')).to_be_visible()
        assert page.locator('.learning-curves').evaluate('(img)=>img.complete && img.naturalWidth>0')
        page.screenshot(path=str(output / 'experimental-dashboard.png'), full_page=True)
        page.set_viewport_size(dict(width=390, height=844))
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.screenshot(path=str(output / 'dashboard-mobile.png'), full_page=True)
        browser.close()
    assert not errors, errors
    result = dict(browser='Installed Microsoft Edge, headless Playwright',
                  viewport=[1440,1100], mobile_viewport=[390,844],
                  checks=['existing simulator step','six curated predictions and separate verification',
                          'stale result clearing after edit','seeded generation','saved dashboard and plot',
                          'mobile dashboard overflow','no browser page errors'], examples=observations, errors=errors)
    (output / 'browser.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
