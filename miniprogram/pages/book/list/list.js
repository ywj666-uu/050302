const app = getApp()

Page({
  data: {
    books: [],
    loading: true,
    hasMore: true,
    page: 1,
    perPage: 20,
    keyword: '',
    filters: {
      status: 'AVAILABLE',
      category: '',
      major_id: '',
      grade_id: ''
    },
    showFilter: false,
    majors: [],
    grades: [],
    categories: ['全部', '教材', '参考书', '小说', '文学', '历史', '哲学', '经济', '管理', '计算机', '英语', '其他']
  },

  onLoad(options) {
    if (options.keyword) {
      this.setData({ keyword: decodeURIComponent(options.keyword) })
    }
    if (options.owner_id) {
      this.setData({ 
        'filters.owner_id': parseInt(options.owner_id),
        'filters.status': ''
      })
    }
    
    this.loadBasicData()
    this.loadBooks()
  },

  onShow() {
    if (this.data.page === 1) {
      this.loadBooks()
    }
  },

  async loadBasicData() {
    try {
      const [majorsResult, gradesResult] = await Promise.all([
        app.request({ url: '/courses/majors' }),
        app.request({ url: '/courses/grades' })
      ])

      this.setData({
        majors: [{ id: '', name: '全部专业' }, ...(majorsResult.majors || [])],
        grades: [{ id: '', name: '全部年级' }, ...(gradesResult.grades || [])]
      })
    } catch (e) {
      console.log('加载基础数据失败', e)
    }
  },

  async loadBooks(append = false) {
    if (!append) {
      this.setData({ loading: true })
    }

    const { page, perPage, keyword, filters } = this.data

    try {
      const params = {
        page,
        per_page: perPage
      }

      if (keyword) {
        params.keyword = keyword
      }

      Object.keys(filters).forEach(key => {
        if (filters[key]) {
          params[key] = filters[key]
        }
      })

      const queryString = Object.keys(params)
        .map(key => `${key}=${encodeURIComponent(params[key])}`)
        .join('&')

      const result = await app.request({ 
        url: `/books?${queryString}`
      })

      const newBooks = result.books || []
      const currentBooks = append ? this.data.books : []

      this.setData({
        books: [...currentBooks, ...newBooks],
        hasMore: newBooks.length === perPage,
        loading: false
      })

    } catch (e) {
      this.setData({ loading: false })
      wx.showToast({
        title: e || '加载失败',
        icon: 'none'
      })
    }
  },

  onSearch(e) {
    const keyword = e.detail.value
    this.setData({ 
      keyword,
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks()
  },

  onClearSearch() {
    this.setData({ 
      keyword: '',
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks()
  },

  onTapFilter() {
    this.setData({ showFilter: !this.data.showFilter })
  },

  onFilterChange(e) {
    const type = e.currentTarget.dataset.type
    const index = e.detail.value
    
    if (type === 'category') {
      const category = this.data.categories[index]
      this.setData({
        'filters.category': category === '全部' ? '' : category
      })
    } else if (type === 'major') {
      const major = this.data.majors[index]
      this.setData({
        'filters.major_id': major.id
      })
    } else if (type === 'grade') {
      const grade = this.data.grades[index]
      this.setData({
        'filters.grade_id': grade.id
      })
    }
  },

  onApplyFilter() {
    this.setData({
      showFilter: false,
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks()
  },

  onResetFilter() {
    this.setData({
      filters: {
        status: 'AVAILABLE',
        category: '',
        major_id: '',
        grade_id: ''
      },
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks()
  },

  onTapBook(e) {
    const bookId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/book/detail/detail?id=${bookId}`
    })
  },

  onLoadMore() {
    if (this.data.hasMore && !this.data.loading) {
      this.setData({ page: this.data.page + 1 })
      this.loadBooks(true)
    }
  },

  onPullDownRefresh() {
    this.setData({
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks().then(() => {
      wx.stopPullDownRefresh()
    })
  }
})
