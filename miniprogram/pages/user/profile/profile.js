const app = getApp()

Page({
  data: {
    userInfo: null,
    isLoggedIn: false,
    isEditMode: false,
    editData: {
      nickname: '',
      student_id: '',
      real_name: '',
      major_id: '',
      grade_id: ''
    },
    majors: [],
    grades: [],
    stats: {
      total_books: 0,
      completed_transactions: 0,
      credit_score: 100
    }
  },

  onLoad(options) {
    const isEdit = options.edit === 'true'
    this.setData({ isEditMode: isEdit })
    this.checkLogin()
    this.loadBasicData()
  },

  onShow() {
    this.checkLogin()
    if (this.data.isLoggedIn) {
      this.loadUserStats()
    }
  },

  checkLogin() {
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    
    this.setData({
      isLoggedIn: !!token,
      userInfo: userInfo
    })

    if (userInfo) {
      this.setData({
        'editData.nickname': userInfo.nickname || '',
        'editData.student_id': userInfo.student_id || '',
        'editData.real_name': userInfo.real_name || '',
        'editData.major_id': userInfo.major?.id || '',
        'editData.grade_id': userInfo.grade?.id || ''
      })
    }
  },

  async loadBasicData() {
    try {
      const [majorsResult, gradesResult] = await Promise.all([
        app.request({ url: '/courses/majors' }),
        app.request({ url: '/courses/grades' })
      ])

      this.setData({
        majors: majorsResult.majors || [],
        grades: gradesResult.grades || []
      })
    } catch (e) {
      console.log('加载基础数据失败', e)
    }
  },

  async loadUserStats() {
    try {
      const [booksResult, transactionsResult] = await Promise.all([
        app.request({ url: `/books?owner_id=${this.data.userInfo.id}&per_page=100` }),
        app.request({ url: '/transactions?status=COMPLETED&per_page=100' })
      ])

      this.setData({
        'stats.total_books': booksResult.total || 0,
        'stats.completed_transactions': transactionsResult.total || 0,
        'stats.credit_score': this.data.userInfo?.credit_score || 100
      })
    } catch (e) {
      console.log('加载用户统计失败', e)
    }
  },

  onTapLogin() {
    wx.navigateTo({
      url: '/pages/user/login/login'
    })
  },

  onTapLogout() {
    wx.showModal({
      title: '提示',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          app.logout()
          this.setData({
            isLoggedIn: false,
            userInfo: null
          })
          wx.showToast({
            title: '已退出登录',
            icon: 'success'
          })
        }
      }
    })
  },

  onInputChange(e) {
    const field = e.currentTarget.dataset.field
    const value = e.detail.value
    this.setData({
      [`editData.${field}`]: value
    })
  },

  onMajorChange(e) {
    const index = e.detail.value
    const major = this.data.majors[index]
    this.setData({
      'editData.major_id': major?.id || ''
    })
  },

  onGradeChange(e) {
    const index = e.detail.value
    const grade = this.data.grades[index]
    this.setData({
      'editData.grade_id': grade?.id || ''
    })
  },

  async onSaveProfile() {
    const { editData } = this.data

    if (editData.student_id && !editData.real_name) {
      wx.showToast({
        title: '请填写真实姓名',
        icon: 'none'
      })
      return
    }

    wx.showLoading({ title: '保存中...' })

    try {
      const updateData = {}
      
      if (editData.nickname) updateData.nickname = editData.nickname
      if (editData.student_id) updateData.student_id = editData.student_id
      if (editData.real_name) updateData.real_name = editData.real_name
      if (editData.major_id) updateData.major_id = editData.major_id
      if (editData.grade_id) updateData.grade_id = editData.grade_id

      const result = await app.request({
        url: '/auth/profile',
        method: 'PUT',
        data: updateData
      })

      wx.hideLoading()

      const newUserInfo = result.user
      app.globalData.userInfo = newUserInfo
      wx.setStorageSync('userInfo', newUserInfo)

      this.setData({
        userInfo: newUserInfo,
        isEditMode: false
      })

      wx.showToast({
        title: '保存成功',
        icon: 'success'
      })

    } catch (e) {
      wx.hideLoading()
      wx.showToast({
        title: e || '保存失败',
        icon: 'none'
      })
    }
  },

  onToggleEdit() {
    this.setData({
      isEditMode: !this.data.isEditMode
    })
  },

  onTapMyBooks() {
    if (!this.data.isLoggedIn) {
      this.onTapLogin()
      return
    }
    wx.navigateTo({
      url: `/pages/book/list/list?owner_id=${this.data.userInfo.id}`
    })
  },

  onTapMyTransactions() {
    if (!this.data.isLoggedIn) {
      this.onTapLogin()
      return
    }
    wx.switchTab({
      url: '/pages/transaction/list/list'
    })
  },

  onTapMyLockers() {
    if (!this.data.isLoggedIn) {
      this.onTapLogin()
      return
    }
    wx.navigateTo({
      url: '/pages/locker/list/list'
    })
  }
})
