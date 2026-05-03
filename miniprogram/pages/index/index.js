const app = getApp()

Page({
  data: {
    userInfo: null,
    isLoggedIn: false,
    recommendations: [],
    popularBooks: [],
    courseBooks: [],
    bannerList: [
      {
        id: 1,
        image: '/assets/banner1.jpg',
        title: '闲置教材循环利用'
      },
      {
        id: 2,
        image: '/assets/banner2.jpg',
        title: '智能匹配高效流转'
      },
      {
        id: 3,
        image: '/assets/banner3.jpg',
        title: '无接触交接更安全'
      }
    ],
    loading: true
  },

  onLoad() {
    this.checkLogin()
  },

  onShow() {
    this.checkLogin()
    if (this.data.isLoggedIn) {
      this.loadData()
    }
  },

  checkLogin() {
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    
    this.setData({
      isLoggedIn: !!token,
      userInfo: userInfo
    })
  },

  async loadData() {
    this.setData({ loading: true })
    
    try {
      const [recResult, popularResult] = await Promise.all([
        app.request({ url: '/recommendations/for-me?limit=6' }),
        app.request({ url: '/recommendations/popular?limit=4' })
      ])
      
      this.setData({
        recommendations: recResult.recommendations || [],
        popularBooks: popularResult.popular_books || []
      })

      if (this.data.userInfo && this.data.userInfo.major) {
        try {
          const courseResult = await app.request({ url: '/recommendations/course-books?limit=4' })
          this.setData({
            courseBooks: (courseResult.required_books || []).concat(courseResult.optional_books || [])
          })
        } catch (e) {
          console.log('获取课程书籍失败', e)
        }
      }
    } catch (e) {
      console.log('加载数据失败', e)
      wx.showToast({
        title: '加载失败',
        icon: 'none'
      })
    } finally {
      this.setData({ loading: false })
    }
  },

  onTapLogin() {
    wx.navigateTo({
      url: '/pages/user/login/login'
    })
  },

  onTapSearch(e) {
    const keyword = e.detail.value
    if (keyword.trim()) {
      wx.navigateTo({
        url: `/pages/book/list/list?keyword=${encodeURIComponent(keyword)}`
      })
    }
  },

  onTapBook(e) {
    const bookId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/book/detail/detail?id=${bookId}`
    })
  },

  onTapUpload() {
    if (!this.data.isLoggedIn) {
      wx.showToast({
        title: '请先登录',
        icon: 'none'
      })
      wx.switchTab({
        url: '/pages/user/profile/profile'
      })
      return
    }
    wx.navigateTo({
      url: '/pages/book/upload/upload'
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

  onTapCourseBooks() {
    if (!this.data.isLoggedIn) {
      this.onTapLogin()
      return
    }
    wx.navigateTo({
      url: '/pages/book/list/list?filter=course'
    })
  },

  onRefresh() {
    if (this.data.isLoggedIn) {
      this.loadData()
    }
  },

  onPullDownRefresh() {
    this.onRefresh()
    setTimeout(() => {
      wx.stopPullDownRefresh()
    }, 1000)
  }
})
