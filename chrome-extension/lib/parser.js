(function () {
  'use strict';

  const Parser = (function () {
    function cleanHtmlTags(str) {
      if (!str) return '';
      return String(str).replace(/<[^>]*>/g, '').trim();
    }

    function extractResumeInfo(item) {
      if (!item) return null;

      const base = item.baseInfo || {};
      const expect = item.resumeExpectInfo || {};
      const recent = item.recentWorkInfo || {};
      const workList = item.work || [];
      const labelList = item.labelList || [];
      const labelSkillList = item.labelSkillList || [];

      const skills = [];
      if (Array.isArray(labelSkillList)) skills.push(...labelSkillList);
      if (Array.isArray(labelList)) skills.push(...labelList);
      if (item.labelNewSkillList) skills.push(...item.labelNewSkillList);
      if (item.labelResumeKeySkillList) skills.push(...item.labelResumeKeySkillList);

      const labels = [];
      if (Array.isArray(labelList)) labels.push(...labelList);

      const work = workList.map(function (w) {
        return {
          company: cleanHtmlTags(w.company || ''),
          position: cleanHtmlTags(w.position || ''),
          industry: cleanHtmlTags(w.industryTag || ''),
          workFunc: w.workFunc || '',
          workFuncStr: w.workFuncStr || '',
          startDate: w.startDate || '',
          endDate: w.endDate || ''
        };
      });

      return {
        encryptUserId: item.encryptUserId || '',
        resumeId: item.resumeId || item.encryptUserId || '',
        userName: cleanHtmlTags(base.userName || base.name || ''),
        sex: base.sexStr || '',
        sexStr: base.sexStr || '',
        age: base.age || '',
        workYear: base.workYearStr || '',
        degree: base.topDegreeStr || '',
        school: cleanHtmlTags(base.topSchoolName || base.schoolName || ''),
        major: cleanHtmlTags(base.topMajorStr || ''),
        area: base.areaStr || '',
        picUrl: base.picUrl || '',
        activeType: item.jobSeekerActiveType || '',
        topSchoolName: base.topSchoolName || '',
        graduateYear: base.graduateYear || '',
        expectArea: expect.expectJobAreaStr || '',
        expectAreaCode: expect.expectJobArea || '',
        expectFunc: expect.expectWorkFuncStr || '',
        expectFuncCode: expect.expectWorkFunc || '',
        expectSalary: expect.expectSalary || '',
        expectSalaryMin: parseInt(expect.expectMinSalary) || 0,
        expectSalaryMax: parseInt(expect.expectMaxSalary) || 0,
        recentCompany: cleanHtmlTags(recent.recentCompany || ''),
        recentPosition: cleanHtmlTags(recent.recentPosition || ''),
        recentIndustry: cleanHtmlTags(recent.recentIndustryStr || ''),
        skills: skills.filter(function (s) { return s; }),
        labels: labels.filter(function (s) { return s; }),
        work: work,
        education: Array.isArray(item.education) ? item.education : [],
        isActive: item.isActive || item.activeStatus || '',
        updateDate: item.updateDate || item.refreshDate || '',
        baseInfo: base,
        resumeExpectInfo: expect,
        recentWorkInfo: recent,
        raw_data: item
      };
    }

    function parseResumeList(json) {
      if (!json) return { resumes: [], pageInfo: {} };
      if (json.code && json.code !== '0' && json.code !== 0) {
        return { resumes: [], pageInfo: { error: json.message || json.msg || 'API error' } };
      }
      const data = json.data || {};
      const list = data.list || [];
      const resumes = list.map(function (item) {
        return extractResumeInfo(item);
      }).filter(function (r) { return r !== null; });

      return {
        resumes: resumes,
        pageInfo: {
          pageNo: data.pageNo || 1,
          totalPages: data.totalPages || 1,
          total: data.total || 0,
          actualTotal: data.actualTotal || resumes.length
        }
      };
    }

    function parseJobList(json) {
      if (!json) return { jobs: [] };
      const data = json.data || json;
      const list = data.list || data.jobs || [];
      const jobs = list.map(function (item) {
        return {
          jobId: item.jobId || item.id || '',
          jobName: cleanHtmlTags(item.jobName || item.title || ''),
          companyName: cleanHtmlTags(item.companyName || item.company || ''),
          salaryFrom: item.salaryFrom || item.salaryMin || 0,
          salaryTo: item.salaryTo || item.salaryMax || 0,
          workArea: item.workArea || item.workAreaStr || item.location || {},
          funcType: item.funcType || item.jobCategory || [],
          degreeFrom: item.degreeFrom || item.education || {},
          workYear: item.workYear || item.experience || {},
          ageFrom: item.ageFrom || 0,
          ageTo: item.ageTo || 0,
          keywords: item.keywords || [],
          publishDate: item.publishDate || ''
        };
      });
      return { jobs: jobs };
    }

    function extractJobInfo(apiResponse) {
      if (!apiResponse) return null;
      var data = apiResponse.data || {};
      var funcType = Array.isArray(data.func_type) ? data.func_type[0] : {};

      return {
        job_id: data.jobId || data.jobid || '',
        job_name: data.job_name || data.jobName || '',
        co_name: data.co_name || data.coName || '',
        func_type: funcType.value || '',
        func_code: funcType.code || '',
        work_area: typeof data.work_area === 'object' ? (data.work_area.value || '') : (data.work_area || ''),
        degree_from: typeof data.degree_from === 'object' ? (data.degree_from.value || '') : (data.degree_from || ''),
        work_year: typeof data.work_year === 'object' ? (data.work_year.value || '') : (data.work_year || ''),
        salary_from: data.salary_from || 0,
        salary_to: data.salary_to || 0,
        age_from: data.age_from || 0,
        age_to: data.age_to || 0,
        job_info: data.job_info || '',
        job_welfare: data.job_welfare || '',
        job_keywords: data.job_keywords || [],
        work_address: data.work_address || '',
        new_salary: data.new_salary || '',
        salary_factor: data.salary_factor || '',
        chat_hruid: data.chat_hruid || '',
        job_status: data.job_status || '',
        term_type: typeof data.term === 'object' ? (data.term.value || '') : (data.term || ''),
        uuid: data.uuid || '',
        pskill_detail: data.pskill_code_detail || '',
        job_welf_detail: data.job_welf_code_detail || '',
        raw_data: apiResponse
      };
    }

    return {
      cleanHtmlTags: cleanHtmlTags,
      extractResumeInfo: extractResumeInfo,
      extractJobInfo: extractJobInfo,
      parseResumeList: parseResumeList,
      parseJobList: parseJobList
    };
  })();

  if (typeof window !== 'undefined') {
    window.JFParser = Parser;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = Parser;
  }
})();
