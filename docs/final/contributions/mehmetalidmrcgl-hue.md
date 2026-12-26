# Mehmet Ali Demircioğlu

GitHub: [@mehmetalidmrcgl-hue](https://github.com/mehmetalidmrcgl-hue)

## Final role

SonarQube configuration and technical debt reporting; architecture and defense material aligned with the implemented TutorBridge code.

## Final work

- `sonar-project.properties`
- `compose.sonarqube.yml`
- `scripts/final/run_sonar_analysis.py`
- `.github/workflows/final-sonar.yml`
- `docs/final/Architecture.md`
- `docs/final/SonarQube-and-Debt.md`
- `docs/final/diagrams/`

## Issue and pull request

- Issue: [#121](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/121)
- Follow-up for the failed new-code coverage gate and remaining findings: [#131](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/131)
- Coverage follow-up pull request: [#132](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/132)
- Pull request: [#122](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/122), targeting `develop`
- Correction commit: `b82e66c`

## Final verification

- Added test-only Chromium JavaScript coverage collection and LCOV conversion for #131, without replacing Berat's browser tests or Python unit coverage. At `e68ca642fc0ce0b23f9022b4374a981882669e58`, all four suites passed and real LCOV was captured. The authenticated Sonar analysis of `9c2954ea3664040aaf40d55086ee43b35a385fb1` imported it and returned gate **OK**, with 100.0% new-code coverage. See the [report](../SonarQube-and-Debt.md).
- At merged source `6f2349f6b93d6ed2cc48675f308a550b44aeb917`, `python scripts/final/run_sonar_analysis.py --coverage-only` passed: 159 unit tests, 951 statements, 713 covered, 74.97% Python statement coverage. [Coverage XML](../reports/coverage-6f2349f.xml).
- SonarQube task `AaKyUfdfoVR5rws4hbXB` succeeded, analysis `AaKyUf44vXOisDOKaklq` reported quality gate **ERROR** because new-code coverage was 0.0% against 80%. Overall Sonar coverage was 48.9%, over a wider scope including JavaScript without a JavaScript coverage report; it is not the Python unit figure. See the [updated report](../SonarQube-and-Debt.md) and [sanitized API evidence](../reports/sonar-analysis-6f2349f.json).
- The five earlier caption bugs are `CLOSED / FIXED` in the new server result. The report commit follows the analyzed SHA and does not represent another product-code analysis.
- Historical `deb425e5` unit run: 96 tests, 937 statements, 499 executed, 53.26%.
- Container and component SVG files passed XML parsing.
- Local SonarQube analysis completed for `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`; task `AaKop2_lQW8MODCwJYAM` succeeded and analysis `AaKop3UKDTzE_SGEVMfF` returned gate `OK` with no evaluated conditions. See [the report](../SonarQube-and-Debt.md) and [API evidence](../reports/sonar-analysis.json) for measurements and limitations.

No Docker product setup, test suite, UI implementation or shared contribution summary was taken over.
