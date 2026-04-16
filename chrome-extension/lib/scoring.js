(function () {
  'use strict';

  const ScoringRules = (function () {
    function ScoringRules() {
      this.JOB_TITLE_WEIGHT = 0.28;
      this.WORK_EXPERIENCE_WEIGHT = 0.28;
      this.HARD_SKILLS_WEIGHT = 0.20;
      this.EDUCATION_WEIGHT = 0.10;
      this.SALARY_WEIGHT = 0.06;
      this.LOCATION_WEIGHT = 0.05;
      this.AGE_WEIGHT = 0.03;

      this.MAX_JOB_TITLE_SCORE = 28;
      this.MAX_WORK_EXPERIENCE_SCORE = 28;
      this.MAX_HARD_SKILLS_SCORE = 20;
      this.MAX_EDUCATION_SCORE = 10;
      this.MAX_SALARY_SCORE = 6;
      this.MAX_LOCATION_SCORE = 5;
      this.MAX_AGE_SCORE = 3;

      this.JOB_TITLE_PARAMS = {
        expect_work_func_score: 28,
        recent_func_type_score: 24,
        work_func_score: 18,
        missing_default_score: 14
      };

      this.WORK_EXPERIENCE_PARAMS = {
        time_weights: [1.0, 0.8, 0.6, 0.4, 0.2],
        position_max_score: 12,
        industry_max_score: 8,
        max_works: 5
      };

      this.HARD_SKILLS_PARAMS = {
        jaccard_weight: 20,
        bonus_scores: {}
      };

      this.DEGREE_PARAMS = {
        degree_scores: {
          '\u535a\u58eb': 10,
          '\u7855\u58eb': 9,
          '\u672c\u79d1': 7,
          '\u5927\u4e13': 5,
          '\u9ad8\u4e2d': 3,
          '\u521d\u4e2d': 1,
          '\u672a\u77e5': 0
        }
      };

      this.SALARY_PARAMS = {
        perfect_ratio: 1.0,
        acceptable_ratio: 0.85,
        default_score: 4
      };

      this.LOCATION_PARAMS = {
        exact_match_score: 5,
        current_location_score: 4,
        same_province_score: 2,
        missing_default_score: 5
      };

      this.AGE_PARAMS = {
        perfect_range: 3,
        slightly_over: 2,
        acceptable_range: 10,
        missing_score: 0,
        format_error_score: 0
      };

      this.GRADES = {
        'S': { min: 85, max: 100, desc: '\u4f18\u79c0\u5339\u914d\uff0c\u5f3a\u70c8\u63a8\u8350' },
        'A': { min: 70, max: 84, desc: '\u826f\u597d\u5339\u914d\uff0c\u63a8\u8350\u9762\u8bd5' },
        'B': { min: 55, max: 69, desc: '\u57fa\u672c\u5339\u914d\uff0c\u53ef\u8003\u8651' },
        'C': { min: 40, max: 54, desc: '\u5339\u914d\u5ea6\u4e00\u822c\uff0c\u9700\u8981\u6743\u8861' },
        'D': { min: 0, max: 39, desc: '\u4e0d\u5339\u914d\uff0c\u4e0d\u63a8\u8350' }
      };

      this.DEGREE_LEVELS = {
        '\u521d\u4e2d\u53ca\u4ee5\u4e0b': 1,
        '\u521d\u4e2d': 1,
        '\u9ad8\u4e2d': 2,
        '\u4e2d\u6280/\u4e13\u4e2d': 3,
        '\u4e2d\u6280': 3,
        '\u4e13\u4e2d': 3,
        '\u6280\u6821': 3,
        '\u5927\u4e13': 4,
        '\u4e13\u79d1': 4,
        '\u672c\u79d1': 5,
        '\u5927\u5b66': 5,
        '\u7855\u58eb': 6,
        '\u7814\u7a76\u751f': 6,
        '\u535a\u58eb': 7,
        '\u672a\u77e5': 0
      };
    }

    ScoringRules.prototype.getGrade = function (score) {
      var thresholds = [
        ['S', 85], ['A', 70], ['B', 55], ['C', 40], ['D', 0]
      ];
      for (var i = 0; i < thresholds.length; i++) {
        if (score >= thresholds[i][1]) {
          return thresholds[i][0];
        }
      }
      return 'D';
    };

    ScoringRules.prototype.getGradeDesc = function (grade) {
      return (this.GRADES[grade] || {}).desc || '';
    };

    ScoringRules.prototype._parseWorkYearRequirement = function (jobData) {
      var workYearStr = (jobData.workYear || {}).value || '';
      if (!workYearStr || workYearStr.indexOf('\u65e0\u8981\u6c42') !== -1) {
        return [0, 99];
      }
      var match = workYearStr.match(/(\d+)[\u5e74][\uff0d\uff0d~\uff5e\u81f3](\d+)[\u5e74]/);
      if (match) {
        return [parseInt(match[1], 10), parseInt(match[2], 10)];
      }
      match = workYearStr.match(/(\d+)[\u5e74]\u53ca\u4ee5\u4e0a/);
      if (match) {
        return [parseInt(match[1], 10), 99];
      }
      return [0, 99];
    };

    ScoringRules.prototype.calculateJobTitleScore = function (resume, jobData) {
      var funcTypeArr = jobData.funcType || [];
      var jobFuncCode = (funcTypeArr[0] || {}).code || '';

      if (!jobFuncCode) {
        var defaultScore = this.JOB_TITLE_PARAMS.missing_default_score || 14;
        return { score: defaultScore, analysis: '\u5c97\u4f4d\u804c\u80fd\u4fe1\u606f\u7f3a\u5931\uff0c\u7ed9\u4e2d\u95f4\u5206' };
      }

      var matchScores = [];
      var matchDetails = [];

      var expectFuncCode = (resume.resumeExpectInfo || {}).expectWorkFunc || '';
      if (expectFuncCode && expectFuncCode === jobFuncCode) {
        var expectStr = (resume.resumeExpectInfo || {}).expectWorkFuncStr || '';
        var score = this.JOB_TITLE_PARAMS.expect_work_func_score || 28;
        matchScores.push(score);
        matchDetails.push('\u671f\u671b\u804c\u4f4d\u5339\u914d\uff1a' + expectStr + '(' + expectFuncCode + ')');
      }

      var recentFuncCode = (resume.recentWorkInfo || {}).recentFuncType || '';
      if (recentFuncCode && recentFuncCode === jobFuncCode) {
        var recentStr = (resume.recentWorkInfo || {}).recentPosition || '';
        var rScore = this.JOB_TITLE_PARAMS.recent_func_type_score || 24;
        matchScores.push(rScore);
        matchDetails.push('\u6700\u8fd1\u5de5\u4f5c\u5339\u914d\uff1a' + recentStr + '(' + recentFuncCode + ')');
      }

      var workList = resume.work || [];
      for (var i = 0; i < workList.length; i++) {
        var workFuncCode = workList[i].workFunc || '';
        if (workFuncCode && workFuncCode === jobFuncCode) {
          var position = workList[i].position || '';
          var wScore = this.JOB_TITLE_PARAMS.work_func_score || 18;
          matchScores.push(wScore);
          matchDetails.push('\u5386\u53f2\u5de5\u4f5c\u5339\u914d\uff1a' + position + '(' + workFuncCode + ')');
          break;
        }
      }

      if (matchScores.length > 0) {
        var bestScore = Math.max.apply(null, matchScores);
        var bestIdx = matchScores.indexOf(bestScore);
        return { score: bestScore, analysis: matchDetails[bestIdx] };
      }

      return { score: 0, analysis: '\u804c\u4f4d\u4e0d\u5339\u914d' };
    };

    ScoringRules.prototype._matchPosition = function (position, jobKeywords) {
      if (!position) return 0;
      var positionLower = position.toLowerCase();
      var score = 0;
      for (var i = 0; i < jobKeywords.length; i++) {
        if (positionLower.indexOf(jobKeywords[i].toLowerCase()) !== -1) {
          score += 5;
        }
      }
      var specialKw = ['\u7ef4\u4fee', '\u7ef4\u62a4', '\u6280\u5de5', '\u5de5\u7a0b\u5e08', '\u4e3b\u7ba1', '\u9886\u73ed'];
      for (var j = 0; j < specialKw.length; j++) {
        if (position.indexOf(specialKw[j]) !== -1) {
          score += 3;
        }
      }
      return Math.min(score, 15);
    };

    ScoringRules.prototype._matchIndustry = function (industry, jobKeywords) {
      if (!industry) return 0;
      var industryLower = industry.toLowerCase();
      var score = 0;
      for (var i = 0; i < jobKeywords.length; i++) {
        if (industryLower.indexOf(jobKeywords[i].toLowerCase()) !== -1) {
          score += 4;
        }
      }
      var specialInd = ['\u7269\u4e1a', '\u5de5\u5382', '\u5236\u9020', '\u623f\u5730\u4ea7', '\u5efa\u7b51'];
      for (var j = 0; j < specialInd.length; j++) {
        if (industry.indexOf(specialInd[j]) !== -1) {
          score += 3;
        }
      }
      return Math.min(score, 10);
    };

    ScoringRules.prototype.calculateWorkExperienceScore = function (resume, jobData, jobKeywords) {
      var workList = resume.work || [];
      if (!workList || workList.length === 0) {
        return { score: 0, analysis: '\u65e0\u5de5\u4f5c\u7ecf\u5386' };
      }

      var timeWeights = this.WORK_EXPERIENCE_PARAMS.time_weights || [1.0, 0.8, 0.6, 0.4, 0.2];
      var maxWorks = this.WORK_EXPERIENCE_PARAMS.max_works || 5;
      var totalScore = 0;
      var analyses = [];

      var limit = Math.min(workList.length, maxWorks);
      for (var i = 0; i < limit; i++) {
        var work = workList[i];
        var timeWeight = timeWeights[Math.min(i, timeWeights.length - 1)];
        var position = work.position || '';
        var company = work.company || '';
        var industry = work.industry || '';

        var workScore = 0;
        var workAnalysis = [];

        var positionMax = this.WORK_EXPERIENCE_PARAMS.position_max_score || 12;
        var positionMatch = this._matchPosition(position, jobKeywords);
        if (positionMatch >= 10) {
          workScore += positionMax;
          workAnalysis.push("\u804c\u4f4d'" + position + "'\u9ad8\u5ea6\u76f8\u5173");
        } else if (positionMatch >= 5) {
          workScore += positionMax * 0.67;
          workAnalysis.push("\u804c\u4f4d'" + position + "'\u90e8\u5206\u76f8\u5173");
        } else if (positionMatch > 0) {
          workScore += positionMax * 0.33;
          workAnalysis.push("\u804c\u4f4d'" + position + "'\u7565\u6709\u76f8\u5173");
        }

        var industryMax = this.WORK_EXPERIENCE_PARAMS.industry_max_score || 8;
        var industryMatch = this._matchIndustry(industry, jobKeywords);
        if (industryMatch >= 7) {
          workScore += industryMax;
          workAnalysis.push("\u884c\u4e1a'" + industry + "'\u5339\u914d");
        } else if (industryMatch >= 4) {
          workScore += industryMax * 0.75;
          workAnalysis.push("\u884c\u4e1a'" + industry + "'\u76f8\u5173");
        } else if (industryMatch > 0) {
          workScore += industryMax * 0.38;
          workAnalysis.push("\u884c\u4e1a'" + industry + "'\u7565\u76f8\u5173");
        }

        var weightedScore = workScore * timeWeight;
        totalScore += weightedScore;

        if (workAnalysis.length > 0) {
          analyses.push(company + '-' + position + ': ' + workAnalysis.join(', '));
        }
      }

      var maxScore = this.MAX_WORK_EXPERIENCE_SCORE;
      var finalScore = Math.min(totalScore, maxScore);
      var analysisText = analyses.length > 0 ? analyses.join('; ') : '\u5de5\u4f5c\u7ecf\u5386\u4e0e\u5c97\u4f4d\u5339\u914d\u5ea6\u4f4e';

      return { score: Math.round(finalScore * 10) / 10, analysis: analysisText };
    };

    ScoringRules.prototype._extractAllSkillsExcludingIndustry = function (resume) {
      var skills = {};

      var workList = resume.work || [];
      for (var i = 0; i < workList.length; i++) {
        if (workList[i].position) skills[workList[i].position.toLowerCase()] = true;
        if (workList[i].workFuncStr) skills[workList[i].workFuncStr.toLowerCase()] = true;
      }

      var baseInfo = resume.baseInfo || {};
      if (baseInfo.topMajorStr) skills[baseInfo.topMajorStr.toLowerCase()] = true;

      var skillArrays = [
        resume.labelList || [],
        resume.labelSkillList || [],
        resume.labelNewSkillList || [],
        resume.labelResumeKeySkillList || []
      ];
      for (var j = 0; j < skillArrays.length; j++) {
        for (var k = 0; k < skillArrays[j].length; k++) {
          if (skillArrays[j][k]) skills[skillArrays[j][k].toLowerCase()] = true;
        }
      }

      var labelTagDetail = resume.labelTagDetail;
      if (labelTagDetail && labelTagDetail.labelTagList) {
        for (var m = 0; m < labelTagDetail.labelTagList.length; m++) {
          var tagInfo = labelTagDetail.labelTagList[m];
          if (tagInfo.tags) {
            for (var n = 0; n < tagInfo.tags.length; n++) {
              if (tagInfo.tags[n]) skills[tagInfo.tags[n].toLowerCase()] = true;
            }
          }
        }
      }

      var recentWork = resume.recentWorkInfo || {};
      if (recentWork.recentPosition) skills[recentWork.recentPosition.toLowerCase()] = true;
      if (recentWork.recentFuncTypeStr) skills[recentWork.recentFuncTypeStr.toLowerCase()] = true;

      var result = [];
      for (var key in skills) {
        if (skills.hasOwnProperty(key) && key !== '') {
          result.push(key);
        }
      }
      return result;
    };

    ScoringRules.prototype.calculateSkillsScore = function (resume, jobKeywords) {
      var resumeSkills = this._extractAllSkillsExcludingIndustry(resume);
      var requiredSkills = [];
      var reqSet = {};
      for (var i = 0; i < jobKeywords.length; i++) {
        var kw = jobKeywords[i].toLowerCase();
        if (kw) {
          requiredSkills.push(kw);
          reqSet[kw] = true;
        }
      }

      var resumeSet = {};
      for (var j = 0; j < resumeSkills.length; j++) {
        resumeSet[resumeSkills[j]] = true;
      }

      var intersectionCount = 0;
      var unionSet = {};
      for (var k in resumeSet) { if (resumeSet.hasOwnProperty(k)) unionSet[k] = true; }
      for (var l = 0; l < requiredSkills.length; l++) {
        unionSet[requiredSkills[l]] = true;
        if (resumeSet[requiredSkills[l]]) intersectionCount++;
      }

      var unionCount = 0;
      for (var u in unionSet) { if (unionSet.hasOwnProperty(u)) unionCount++; }

      if (unionCount === 0) {
        return { score: 0, analysis: '\u65e0\u6280\u80fd\u4fe1\u606f' };
      }

      var jaccard = intersectionCount / unionCount;
      var jaccardWeight = this.HARD_SKILLS_PARAMS.jaccard_weight || 20;
      var finalScore = jaccard * jaccardWeight;

      var bonus = 0;
      var bonusItems = [];
      var bonusScores = this.HARD_SKILLS_PARAMS.bonus_scores || {};
      for (var skillName in bonusScores) {
        if (bonusScores.hasOwnProperty(skillName)) {
          for (var rk in resumeSet) {
            if (resumeSet.hasOwnProperty(rk) && rk.indexOf(skillName.toLowerCase()) !== -1) {
              bonus += bonusScores[skillName];
              bonusItems.push(skillName);
              break;
            }
          }
        }
      }

      var maxScore = this.MAX_HARD_SKILLS_SCORE;
      finalScore = Math.min(finalScore + bonus, maxScore);

      var analysisParts = [];
      if (intersectionCount > 0) {
        analysisParts.push('\u5339\u914d' + intersectionCount + '/' + requiredSkills.length + '\u4e2a\u6280\u80fd');
      }
      if (bonusItems.length > 0) {
        analysisParts.push('\u989d\u5916\u52a0\u5206: ' + bonusItems.join(', '));
      }

      var analysisText = analysisParts.length > 0 ? analysisParts.join('; ') : '\u65e0\u5339\u914d\u5173\u952e\u8bcd';
      return { score: Math.round(finalScore * 10) / 10, analysis: analysisText };
    };

    ScoringRules.prototype.calculateAgeScore = function (resume, jobData) {
      var baseInfo = resume.baseInfo || {};
      var ageStr = baseInfo.age || '';

      if (!ageStr || ageStr === '') {
        return { score: this.AGE_PARAMS.missing_score || 0, analysis: '\u5e74\u9f84\u4fe1\u606f\u7f3a\u5931' };
      }

      var age = parseInt(ageStr, 10);
      if (isNaN(age)) {
        return { score: this.AGE_PARAMS.format_error_score || 0, analysis: '\u5e74\u9f84\u683c\u5f0f\u9519\u8bef' };
      }

      var ageFrom = jobData.ageFrom || 25;
      var ageTo = jobData.ageTo || 48;

      var maxScore = this.MAX_AGE_SCORE;
      var perfectRange = this.AGE_PARAMS.perfect_range || maxScore;
      var slightlyOver = this.AGE_PARAMS.slightly_over || Math.round(maxScore * 0.67 * 10) / 10;
      var acceptableRange = this.AGE_PARAMS.acceptable_range || 10;

      var score, analysis;
      if (age >= ageFrom && age <= ageTo) {
        score = maxScore;
        analysis = age + '\u5c81\uff0c\u7b26\u5408\u8981\u6c42(' + ageFrom + '-' + ageTo + '\u5c81)';
      } else if (age >= ageFrom - acceptableRange && age < ageFrom) {
        score = slightlyOver;
        analysis = age + '\u5c81\uff0c\u7565\u4f4e\u4e8e\u8981\u6c42(' + ageFrom + '\u5c81)';
      } else if (age > ageTo && age <= ageTo + acceptableRange) {
        score = slightlyOver;
        analysis = age + '\u5c81\uff0c\u7565\u9ad8\u4e8e\u8981\u6c42(' + ageTo + '\u5c81)';
      } else {
        var minScore = Math.max(1, Math.round(maxScore * 0.1 * 10) / 10);
        score = minScore;
        if (age < ageFrom - acceptableRange) {
          analysis = age + '\u5c81\uff0c\u504f\u5c0f';
        } else {
          analysis = age + '\u5c81\uff0c\u504f\u5927';
        }
      }

      return { score: score, analysis: analysis };
    };

    ScoringRules.prototype.calculateDegreeScore = function (resume, jobData) {
      var baseInfo = resume.baseInfo || {};
      var degree = baseInfo.topDegreeStr || '';

      if (!degree || degree === '') {
        return { score: 0, analysis: '\u5b66\u5386\u4fe1\u606f\u7f3a\u5931' };
      }

      var degreeRequirement = ((jobData.degreeFrom || {}).value) || '';
      var degreeScores = this.DEGREE_PARAMS.degree_scores || {
        '\u535a\u58eb': 10, '\u7855\u58eb': 9, '\u672c\u79d1': 7, '\u5927\u4e13': 5,
        '\u9ad8\u4e2d': 3, '\u521d\u4e2d': 1, '\u672a\u77e5': 0
      };

      var degreeLevels = this.DEGREE_LEVELS;
      if (!degreeLevels.hasOwnProperty(degree)) {
        return { score: 0, analysis: '\u65e0\u6cd5\u8bc6\u522b\u5b66\u5386: ' + degree };
      }

      var maxScore = this.MAX_EDUCATION_SCORE;
      var score, analysis;

      if (degreeRequirement && degreeLevels.hasOwnProperty(degreeRequirement)) {
        var requirementLevel = degreeLevels[degreeRequirement];
        var candidateLevel = degreeLevels[degree];

        if (candidateLevel >= requirementLevel) {
          score = maxScore;
          analysis = degree + '\uff0c\u7b26\u5408\u8981\u6c42(' + degreeRequirement + '\u53ca\u4ee5\u4e0a)';
        } else {
          score = Math.round(maxScore * 0.4 * 10) / 10;
          analysis = degree + '\uff0c\u4f4e\u4e8e\u8981\u6c42(' + degreeRequirement + ')';
        }
      } else {
        score = degreeScores[degree] || 0;
        score = Math.min(score, maxScore);
        score = Math.round(score * 10) / 10;
        analysis = degree;
      }

      return { score: score, analysis: analysis };
    };

    ScoringRules.prototype.calculateSalaryScore = function (resume, jobData) {
      var expectSalary = (resume.resumeExpectInfo || {}).expectSalary || '';
      var defaultScore = this.SALARY_PARAMS.default_score || Math.round(this.MAX_SALARY_SCORE * 0.67 * 10) / 10;

      if (!expectSalary || expectSalary === '') {
        return { score: defaultScore, analysis: '\u671f\u671b\u85aa\u8d44\u672a\u586b\u5199' };
      }

      var match = expectSalary.match(/(\d+)/);
      if (!match) {
        return { score: 0, analysis: '\u85aa\u8d44\u683c\u5f0f\u9519\u8bef' };
      }

      var salaryNum = parseInt(match[1], 10);
      var salaryFrom = jobData.salaryFrom || 0;
      var salaryTo = jobData.salaryTo || 99999;
      var maxScore = this.MAX_SALARY_SCORE;

      if (salaryFrom === 0 && salaryTo === 99999) {
        return { score: maxScore, analysis: expectSalary };
      }

      if (salaryNum <= salaryTo) {
        if (salaryNum < salaryFrom) {
          return { score: maxScore, analysis: expectSalary + '\uff0c\u4f4e\u4e8e\u9884\u7b97\u4e0b\u9650' };
        } else {
          return { score: maxScore, analysis: expectSalary + '\uff0c\u7b26\u5408\u9884\u7b97' };
        }
      }

      var excessRatio = (salaryNum - salaryTo) / salaryTo;
      var score;
      if (excessRatio <= 0.2) {
        score = maxScore * (1 - excessRatio / 0.2 * 0.67);
        score = Math.round(score * 10) / 10;
        score = Math.max(Math.round(maxScore * 0.67 * 10) / 10, score);
        return { score: score, analysis: expectSalary + '\uff0c\u8d85\u51fa\u9884\u7b97' + Math.round(excessRatio * 100) + '%' };
      } else {
        var minScore = Math.round(maxScore * 0.1 * 10) / 10;
        return { score: minScore, analysis: expectSalary + '\uff0c\u8d85\u51fa\u9884\u7b97\u592a\u591a' };
      }
    };

    ScoringRules.prototype.calculateLocationScore = function (resume, jobData) {
      var workArea = ((jobData.workArea || {}).value) || '';
      var missingDefault = this.LOCATION_PARAMS.missing_default_score || this.MAX_LOCATION_SCORE;

      if (!workArea) {
        return { score: missingDefault, analysis: '\u5de5\u4f5c\u5730\u70b9\u4fe1\u606f\u7f3a\u5931' };
      }

      var expectArea = (resume.resumeExpectInfo || {}).expectJobAreaStr || '';
      var currentArea = (resume.baseInfo || {}).areaStr || '';

      var maxScore = this.MAX_LOCATION_SCORE;
      var exactMatchScore = this.LOCATION_PARAMS.exact_match_score || maxScore;
      var currentLocationScore = this.LOCATION_PARAMS.current_location_score || Math.round(maxScore * 0.8 * 10) / 10;
      var sameProvinceScore = this.LOCATION_PARAMS.same_province_score || Math.round(maxScore * 0.4 * 10) / 10;

      if (expectArea && expectArea.indexOf(workArea) !== -1) {
        return { score: exactMatchScore, analysis: '\u671f\u671b\u5730\u533a\u5339\u914d\uff1a' + expectArea };
      }

      if (currentArea && currentArea.indexOf(workArea) !== -1) {
        return { score: currentLocationScore, analysis: '\u5f53\u524d\u5728\u76ee\u6807\u5730\uff1a' + currentArea };
      }

      if (currentArea && workArea) {
        var currentProvince = currentArea.length >= 2 ? currentArea.substring(0, 2) : currentArea;
        var workProvince = workArea.length >= 2 ? workArea.substring(0, 2) : workArea;
        if (currentProvince === workProvince) {
          return { score: sameProvinceScore, analysis: '\u540c\u7701\uff1a' + currentArea + ' \u2192 ' + workArea };
        }
      }

      if (currentArea) {
        return { score: 0, analysis: '\u5f02\u5730\uff1a' + currentArea + ' \u2192 ' + workArea };
      } else {
        var partialScore = Math.round(maxScore * 0.4 * 10) / 10;
        return { score: partialScore, analysis: '\u5730\u533a\u4fe1\u606f\u7f3a\u5931' };
      }
    };

    ScoringRules.prototype.scoreResume = function (resume, jobData) {
      var jobKeywords = jobData.keywords || [];

      var jobTitleResult = this.calculateJobTitleScore(resume, jobData);
      var workExpResult = this.calculateWorkExperienceScore(resume, jobData, jobKeywords);
      var skillsResult = this.calculateSkillsScore(resume, jobKeywords);
      var degreeResult = this.calculateDegreeScore(resume, jobData);
      var salaryResult = this.calculateSalaryScore(resume, jobData);
      var locationResult = this.calculateLocationScore(resume, jobData);
      var ageResult = this.calculateAgeScore(resume, jobData);

      var total = jobTitleResult.score + workExpResult.score + skillsResult.score +
        degreeResult.score + salaryResult.score + locationResult.score + ageResult.score;
      total = Math.round(Math.min(total, 100) * 10) / 10;

      var grade = this.getGrade(total);

      return {
        scores: {
          jobTitle: jobTitleResult.score,
          workExperience: workExpResult.score,
          skills: skillsResult.score,
          degree: degreeResult.score,
          salary: salaryResult.score,
          location: locationResult.score,
          age: ageResult.score
        },
        analysis: {
          jobTitle: jobTitleResult.analysis,
          workExperience: workExpResult.analysis,
          skills: skillsResult.analysis,
          degree: degreeResult.analysis,
          salary: salaryResult.analysis,
          location: locationResult.analysis,
          age: ageResult.analysis
        },
        total: total,
        grade: grade,
        gradeDesc: this.getGradeDesc(grade)
      };
    };

    ScoringRules.prototype.checkMandatoryFilters = function (resume, mandatoryRules) {
      var reasons = [];
      var objFilters = (mandatoryRules || {}).objective_filters || {};

      var degreeFilter = objFilters.degree || {};
      if (degreeFilter.enabled) {
        var minDegreeCode = degreeFilter.degree_code || '';
        if (minDegreeCode) {
          var resumeDegreeCode = (resume.baseInfo || {}).topDegree || '';
          if (resumeDegreeCode) {
            var rCode = parseInt(resumeDegreeCode, 10);
            var mCode = parseInt(minDegreeCode, 10);
            if (!isNaN(rCode) && !isNaN(mCode) && rCode < mCode) {
              reasons.push('\u5b66\u5386\u4e0d\u8db3\uff1a\u8981\u6c42' + (degreeFilter.min_degree || '') + '\u4ee5\u4e0a\uff0c\u5f53\u524d' + ((resume.baseInfo || {}).topDegreeStr || ''));
            }
          }
        }
      }

      var ageFilter = objFilters.age || {};
      if (ageFilter.enabled) {
        var minAge = ageFilter.min_age;
        var maxAge = ageFilter.max_age;
        if (minAge != null || maxAge != null) {
          var resumeAge = (resume.baseInfo || {}).age;
          if (resumeAge) {
            var ageInt = parseInt(resumeAge, 10);
            if (!isNaN(ageInt)) {
              if (minAge != null && ageInt < minAge) {
                reasons.push('\u5e74\u9f84\u8fc7\u5c0f\uff1a\u8981\u6c42' + minAge + '\u5c81\u4ee5\u4e0a\uff0c\u5f53\u524d' + resumeAge + '\u5c81');
              }
              if (maxAge != null && ageInt > maxAge) {
                reasons.push('\u5e74\u9f84\u8fc7\u5927\uff1a\u8981\u6c42' + maxAge + '\u5c81\u4ee5\u4e0b\uff0c\u5f53\u524d' + resumeAge + '\u5c81');
              }
            }
          }
        }
      }

      var workYearFilter = objFilters.work_year || {};
      if (workYearFilter.enabled) {
        var minWorkYears = workYearFilter.min_work_years;
        if (minWorkYears != null) {
          var resumeWorkYear = (resume.baseInfo || {}).workYearStr || '';
          if (resumeWorkYear) {
            var wyMatch = resumeWorkYear.match(/(\d+)/);
            if (wyMatch) {
              var resumeYears = parseInt(wyMatch[1], 10);
              if (resumeYears < minWorkYears) {
                reasons.push('\u5de5\u4f5c\u5e74\u9650\u4e0d\u8db3\uff1a\u8981\u6c42' + minWorkYears + '\u5e74\u4ee5\u4e0a\uff0c\u5f53\u524d' + resumeWorkYear);
              }
            }
          }
        }
      }

      var genderFilter = objFilters.gender || {};
      if (genderFilter.enabled) {
        var requiredGender = genderFilter.required_gender || '';
        if (requiredGender) {
          var resumeGender = (resume.baseInfo || {}).gender || '';
          if (resumeGender && resumeGender !== requiredGender) {
            reasons.push('\u6027\u522b\u4e0d\u7b26\uff1a\u8981\u6c42' + requiredGender + '\uff0c\u5f53\u524d' + ((resume.baseInfo || {}).genderStr || ''));
          }
        }
      }

      var passed = reasons.length === 0;
      var reasonText = reasons.join('; ');
      return { passed: passed, reason: reasonText };
    };

    return ScoringRules;
  })();

  if (typeof window !== 'undefined') {
    window.JFScoringRules = ScoringRules;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = ScoringRules;
  }
})();
